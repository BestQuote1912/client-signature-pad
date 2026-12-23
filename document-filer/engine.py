"""Reading, scoring and moving. No window code in here, so it can be tested on its own."""
import asyncio
import datetime as dt
import json
import os
import re
import shutil
import sys
import threading
import time
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from rules import FORMS, LEAVE_ALONE, MISC, RULES, STANDARD

MAX_PAGES = 3             # the first pages say what a document is
MAX_BYTES = 80 * 1024 * 1024
THRESHOLD = 5.0           # below this the document goes to Misc
MARGIN = 2.0              # the winner must beat the runner-up by this much
TITLE_CHARS = 500
HINT_CAP = 6.0
IMAGES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".heic", ".heif"}
SKIP_EXT = {".tmp", ".crdownload", ".part", ".partial", ".download", ".lnk", ".url", ".ini", ".db", ".lock"}


# ------------------------------------------------------------------ reading

def _ocr_image(img):
    """Text in a picture, using the reader built into Windows. Nothing leaves the PC."""
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise RuntimeError("Windows has no text recognition language installed")
    limit = min(int(OcrEngine.max_image_dimension), 2600)
    img = img.convert("RGBA")
    if max(img.size) > limit:
        img.thumbnail((limit, limit))

    async def run():
        writer = DataWriter()
        writer.write_bytes(img.tobytes())
        bitmap = SoftwareBitmap.create_copy_from_buffer(
            writer.detach_buffer(), BitmapPixelFormat.RGBA8, img.width, img.height)
        result = await engine.recognize_async(bitmap)
        return "\n".join(line.text for line in result.lines)

    return asyncio.run(run())


def ocr(img):
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img)
    best = _ocr_image(img)
    if len(re.findall(r"[A-Za-z]{3,}", best)) < 8:          # probably sideways
        for angle in (90, 270, 180):
            text = _ocr_image(img.rotate(angle, expand=True))
            if len(re.findall(r"[A-Za-z]{3,}", text)) > len(re.findall(r"[A-Za-z]{3,}", best)):
                best = text
    return best


def _read_pdf(path):
    import pypdfium2 as pdfium
    try:
        pdf = pdfium.PdfDocument(str(path))
    except pdfium.PdfiumError as e:
        if "password" in str(e).lower():
            return "", "password protected"
        return "", "could not be opened"
    note, parts = "", []
    try:
        for i in range(min(len(pdf), MAX_PAGES)):
            page = pdf[i]
            textpage = page.get_textpage()
            text = textpage.get_text_bounded()
            textpage.close()
            if len(text.strip()) < 40:
                try:
                    text = ocr(page.render(scale=2.5).to_pil())
                except Exception as e:
                    note = "scan could not be read (%s)" % (e or type(e).__name__)
            page.close()
            parts.append(text)
    finally:
        pdf.close()
    return "\n".join(parts), note


def _read_image(path):
    from PIL import Image
    if path.suffix.lower() in (".heic", ".heif"):
        import pillow_heif
        pillow_heif.register_heif_opener()
    with Image.open(path) as img:
        img.load()
        return ocr(img), ""


def _read_office(path):
    wanted = re.compile(r"(word/(document|header\d*|footer\d*)|xl/sharedStrings|xl/worksheets/sheet[12]|ppt/slides/slide[123])\.xml$")
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if wanted.match(name) and z.getinfo(name).file_size < MAX_BYTES:
                root = ElementTree.fromstring(z.read(name))
                for para in root.iter():
                    if para.tag.endswith(("}p", "}si", "}is")):
                        parts.append("".join(t.text or "" for t in para.iter() if t.tag.endswith("}t")))
    return "\n".join(parts), ""


def _read_raw(path):
    """Old .doc/.xls files and Outlook .msg files: pull out the readable runs of text."""
    data = path.read_bytes()
    wide = re.findall(rb"(?:[\x20-\x7e]\x00){5,}", data)
    narrow = re.findall(rb"[\x20-\x7e]{6,}", data)
    text = "\n".join([w.decode("utf-16-le") for w in wide] + [n.decode("ascii") for n in narrow])
    return text[:60000], ""


def _read_text(path):
    text = path.read_bytes()[:200000].decode("utf-8", "replace")
    if path.suffix.lower() in (".html", ".htm", ".eml"):
        text = re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", text)
    return text, ""


def read_document(path):
    """Returns (text, note). An unreadable file gives empty text and says why."""
    path = Path(path)
    ext = path.suffix.lower()
    try:
        if path.stat().st_size > MAX_BYTES:
            return "", "too large to read"
        if ext == ".pdf":
            return _read_pdf(path)
        if ext in IMAGES:
            return _read_image(path)
        if ext in (".docx", ".docm", ".dotx", ".xlsx", ".xlsm", ".pptx"):
            return _read_office(path)
        if ext in (".doc", ".xls", ".msg", ".rtf"):
            return _read_raw(path)
        if ext in (".txt", ".csv", ".eml", ".html", ".htm"):
            return _read_text(path)
    except PermissionError:
        raise
    except Exception as e:
        return "", "could not be read (%s)" % (e or type(e).__name__)
    return "", "not a type I can read"


# ------------------------------------------------------------------ scoring

def norm(text):
    text = re.sub(r"['’`]", "", text)
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()).strip() + " "


def norm_name(stem):
    stem = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stem)
    return norm(stem)


def classify(filename, text, folders=None, own_words=None):
    """Pick a subfolder. Returns (folder, reason).

    folders    subfolders that exist for this client (any extra ones match on their own name)
    own_words  {folder: [phrases]} added by the user; these outrank the built-in ones
    """
    own_words = own_words or {}
    name = norm_name(Path(filename).stem)
    body = norm(text)
    title = norm(text.strip()[:TITLE_CHARS])
    rules = {f: r for f, r in RULES.items()}
    known = {f.lower() for f in rules}
    for f in list(folders or []) + list(own_words):
        if f.lower() not in known and f.lower() != MISC.lower():
            rules[f] = {}
            known.add(f.lower())

    # "pension income" in a filename also contains "income": the longer phrase owns those words.
    in_name = {f: [p for p in [f] + r.get("name", []) + r.get("strong", []) if norm(p) in name] for f, r in rules.items()}
    longest_first = sorted({norm(p) for ps in in_name.values() for p in ps}, key=len, reverse=True)
    covered = {p for p in longest_first if any(p in q and p != q for q in longest_first)}

    scores = []
    for folder, r in rules.items():
        vetoed = any(norm(p) in body or norm(p) in name for p in r.get("unless", []))
        best, why, hints = 0.0, [], 0.0
        for p in own_words.get(folder, []):
            if norm(p).strip() and (norm(p) in name or norm(p) in body):
                best += 14
                why.append('your words "%s"' % p)
        if not vetoed:
            named = [p for p in in_name[folder] if norm(p) not in covered]
            if named:
                longest = max(named, key=len)
                best += 7 + min(len(longest), 20) / 4         # a longer phrase is a surer match
                why.append('filename says "%s"' % longest)
            strong = [p for p in r.get("strong", []) if norm(p) in body]
            top = [p for p in strong if norm(p) in title]
            if top:
                best += 8 + min(len(top) - 1, 2)
                why.append('titled "%s"' % max(top, key=len))
            elif strong:
                best += 4 + min(len(strong) - 1, 2)
                why.append('mentions "%s"' % max(strong, key=len))
            found = [p for p in r.get("hint", []) if norm(p) in body]
            hints = min(len(found) * 1.5, HINT_CAP)
            if folder == "ID" and re.search(r"P[<«][A-Z]{3}[A-Z<«]{5,}", text.replace(" ", "")):
                best += 10
                why.append("passport code line")
            if found and not why:
                why.append("contains " + ", ".join('"%s"' % p for p in found[:4]))
        scores.append((best + hints, folder, "; ".join(why)))

    scores.sort(key=lambda s: -s[0])
    first, second = scores[0], scores[1]
    if first[0] < THRESHOLD:
        return MISC, "nothing matched clearly enough"
    if first[0] - second[0] < MARGIN:
        return MISC, "could be %s or %s" % (first[1], second[1])
    return first[1], first[2]


# ------------------------------------------------------------------ files

def is_candidate(name, leave_alone):
    low = name.lower()
    if low.endswith(tuple(" - %s.pdf" % n.lower() for n in STANDARD.values())):
        return False
    return not (low.startswith(("~$", ".", "~")) or Path(low).suffix in SKIP_EXT or low in leave_alone)


def free_path(folder, name):
    target = Path(folder) / name
    stem, ext, n = target.stem, target.suffix, 2
    while target.exists():
        target = Path(folder) / ("%s (%d)%s" % (stem, n, ext))
        n += 1
    return target


def move(src, folder):
    """Move without ever overwriting. os.rename refuses an existing name on Windows."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    target = free_path(folder, Path(src).name)
    os.rename(src, target)
    return target


def subfolders(folder):
    with os.scandir(folder) as it:
        return [e.name for e in it if e.is_dir() and not e.name.startswith(".")]


def real_folder(client, wanted):
    """The client's own spelling of a subfolder, or the standard one if they don't have it yet."""
    for name in subfolders(client):
        if name.strip().lower() == wanted.lower():
            return Path(client) / name
    return Path(client) / wanted


def is_template(path):
    return Path(path).name.lower().startswith("new client folder")


def check_client_name(name):
    """Tidy a typed client name, or say what's wrong with it. Windows forbids some characters in folder names."""
    name = " ".join(name.split()).rstrip(". ")
    if not name:
        raise ValueError("Type the client's name first.")
    bad = sorted(set(re.findall(r'[<>:"/\\|?*]', name)))
    if bad:
        raise ValueError("A folder name can't contain %s" % " ".join(bad))
    if len(name) > 80:
        raise ValueError("That name is too long. Keep it under 80 characters.")
    if is_template(name) or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        raise ValueError("That name can't be used for a client.")
    return name


def form_text(text):
    """The forms' font has no letters such as č, so use the plain letter for those. é and ü are fine."""
    def plain(c):
        try:
            c.encode("cp1252")
            return c
        except UnicodeEncodeError:
            return unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode() or "?"
    return "".join(plain(c) for c in unicodedata.normalize("NFC", text))


def fill_form(path, values):
    """Type values into the boxes of a PDF form. Raises if it isn't the form we expect."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, TextStringObject

    writer = PdfWriter(clone_from=PdfReader(str(path)))
    boxes = {}
    for page in writer.pages:
        for ref in page.get("/Annots") or []:
            box = ref.get_object()
            if box.get("/FT") == "/Tx" and box.get("/T") in values:
                boxes[box["/T"]] = (page, box)
    if set(boxes) != set(values):
        raise ValueError("the form has changed")
    for field, text in values.items():
        page, box = boxes[field]
        box.pop("/DV", None)                          # the value a Reset button would bring back
        if text:
            text = form_text(text)
            x1, _, x2, _ = (float(n) for n in box["/Rect"])
            size = max(6, min(12, (abs(x2 - x1) - 6) / (0.56 * len(text))))      # shrink a long name to fit
            writer.update_page_form_field_values(page, {field: (text, "", size)}, auto_regenerate=False)
        else:
            box[NameObject("/V")] = TextStringObject("")
            box.pop("/AP", None)                      # the drawn copy of the old text
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)   # drops the old text for good
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as f:
        writer.write(f)
    os.replace(tmp, path)


def client_folders(root, single, depth=2):
    """Every client folder to look after: root itself, or the folders below it laid out like the template."""
    if single:
        return [str(root)]
    known = {f.lower() for f in RULES} | {MISC.lower()}
    found = []

    def look(folder, left):
        for name in subfolders(folder):
            path = os.path.join(folder, name)
            if is_template(path):
                continue
            try:
                subs = subfolders(path)
            except OSError:
                continue
            if sum(s.strip().lower() in known for s in subs) >= 2:
                found.append(path)
            elif left > 1:
                look(path, left - 1)

    look(str(root), depth)
    return found


class Store:
    """Settings, history and the list of files that were there before the app started."""

    def __init__(self, folder):
        self.dir = Path(folder)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.settings = {"root": "", "single": False, "paused": False, "own_words": {}, "leave_alone": LEAVE_ALONE}
        self.settings.update(self._load("settings.json", {}))
        self.history = self._load("history.json", [])
        known = self._load("known.json", {})
        self.known, self.seen = known.get("files", {}), set(known.get("folders", []))

    def _load(self, name, default):
        try:
            return json.loads((self.dir / name).read_text("utf-8"))
        except FileNotFoundError:
            return default
        except ValueError:
            os.replace(self.dir / name, self.dir / (name + ".damaged"))
            return default

    def _save(self, name, data):
        with self.lock:
            tmp = self.dir / (name + ".new")
            tmp.write_text(json.dumps(data, indent=1), "utf-8")
            os.replace(tmp, self.dir / name)

    def save_settings(self):
        self._save("settings.json", self.settings)

    def save_known(self):
        self._save("known.json", {"files": self.known, "folders": sorted(self.seen)})

    def save_history(self):
        self.history = self.history[-5000:]
        self._save("history.json", self.history)


def ident(path):
    s = os.stat(path)
    return "%s|%d|%d" % (os.path.basename(path).lower(), s.st_size, int(s.st_mtime))


class Filer:
    def __init__(self, store):
        self.store = store
        self.pending = {}         # path -> ident at the last look, to spot files still copying
        self.plans = {}           # path -> (ident, folder, why), so a file someone has open is only read once
        self.missing = {}         # path of a file being left alone -> how many looks it has been gone for
        self.busy = threading.RLock()
        self.clients = 0

    def _loose(self, client):
        leave = {n.lower() for n in self.store.settings["leave_alone"]}
        with os.scandir(client) as it:
            return [e.path for e in it if e.is_file() and is_candidate(e.name, leave)]

    def start_watching(self, root, single):
        """Remember what is already lying loose, so only files that arrive from now on are moved."""
        with self.busy:
            folders = client_folders(root, single)
            if not folders:
                raise ValueError("No client folders found in there. A client folder is one with subfolders such as "
                                 "Bank Stats, ID and Income.")
            known = {}
            for c in folders:
                for p in self._loose(c):
                    known[p] = ident(p)
            self.store.known, self.store.seen = known, set(folders)
            self.store.settings.update(root=str(root), single=single)
            self.store.save_known()
            self.store.save_settings()
            self.pending, self.clients = {}, len(folders)
            return len(folders), len(known)

    def new_client(self, name):
        """Copy the blank template into the Clients folder under the client's name, and put the
        name on and inside the standard forms. Returns (new folder, forms that couldn't be filled in)."""
        name = check_client_name(name)
        root = self.store.settings["root"]
        if not root or self.store.settings["single"] or not os.path.isdir(root):
            raise ValueError("Choose your Clients folder first.")
        with self.busy:                       # so the folder isn't looked at while it's half copied
            target = os.path.join(root, name)
            if os.path.exists(target):
                raise FileExistsError("There's already a client folder called %s." % name)
            template = os.path.join(root, "New Client Folder")
            try:
                if os.path.isdir(template):
                    shutil.copytree(template, target)
                else:
                    os.mkdir(target)
                    for f in [*RULES, MISC]:
                        os.mkdir(os.path.join(target, f))
                failed = []
                for old, short in STANDARD.items():
                    form = os.path.join(target, old)
                    if os.path.exists(form):
                        named = os.path.join(target, "%s - %s.pdf" % (name, short))
                        os.rename(form, named)
                        try:
                            fill_form(named, {k: v.format(name=name) for k, v in FORMS[short].items()})
                        except Exception:
                            failed.append(os.path.basename(named))
            except Exception:
                shutil.rmtree(target, ignore_errors=True)       # ours: it didn't exist a moment ago
                raise
            for p in self._loose(target):     # the template's own files stay where the template has them
                self.store.known[p] = ident(p)
            self.store.seen.add(target)
            self.store.save_known()
            self.clients += 1
            return target, failed

    def scan(self):
        """One look round. Returns the history entries for anything moved."""
        s = self.store
        root = s.settings["root"]
        if not root or s.settings["paused"]:
            return []
        if not os.path.isdir(root):
            raise FileNotFoundError("Can't find %s" % root)
        done, pending, changed = [], {}, False
        with self.busy:
            folders = client_folders(root, s.settings["single"])
            self.clients = len(folders)
            idents = set(s.known.values())
            for client in folders:
                try:
                    loose = self._loose(client)
                    if client not in s.seen:
                        # A renamed client folder: its old loose files are not new arrivals.
                        for p in loose:
                            if ident(p) in idents:
                                s.known[p] = ident(p)
                        s.seen.add(client)
                        changed = True
                except OSError:
                    continue
                # A file left alone stays that way when it's edited. Once it has really gone, not just
                # vanished for a moment while being saved, a new file with its name counts as new.
                here = set(loose)
                for p in [k for k in s.known if os.path.dirname(k) == client]:
                    self.missing[p] = 0 if p in here else self.missing.get(p, 0) + 1
                    if self.missing[p] >= 3:
                        del s.known[p], self.missing[p]
                        changed = True
                for p in loose:
                    try:
                        now = ident(p)
                        if p in s.known:
                            if s.known[p] != now:
                                s.known[p] = now
                                changed = True
                            continue
                        if self.pending.get(p) != now:       # new, or still copying: look again next time
                            pending[p] = now
                            continue
                        if self.plans.get(p, ("",))[0] != now:
                            self.plans[p] = (now, *self.suggest(p, client))
                        done.append(self.file_one(p, client, *self.plans[p][1:]))
                    except (PermissionError, FileNotFoundError):
                        pending[p] = self.pending.get(p, "")  # open in another program, or gone
            self.pending = pending
            self.plans = {p: plan for p, plan in self.plans.items() if p in pending}
            if changed:
                s.save_known()
        return done

    def suggest(self, path, client):
        text, note = read_document(path)
        folder, why = classify(os.path.basename(path), text, subfolders(client), self.store.settings["own_words"])
        if note:
            why = note if folder == MISC else "%s; %s" % (why, note)
        return folder, why

    def file_one(self, path, client, folder=None, why=None):
        with self.busy:
            if folder is None:
                folder, why = self.suggest(path, client)
            target = move(path, real_folder(client, folder))
            entry = {"when": dt.datetime.now().isoformat(timespec="seconds"), "client": client, "from": str(path),
                     "to": str(target), "folder": folder, "why": why}
            self.store.history.append(entry)
            self.store.save_history()
            return entry

    def undo(self, entry):
        """Put a file back where it was and leave it there."""
        with self.busy:
            back = free_path(os.path.dirname(entry["from"]), os.path.basename(entry["from"]))
            os.rename(entry["to"], back)
            self.store.known[str(back)] = ident(back)
            self.store.save_known()
            entry.update(to=str(back), folder="(put back)", why="undone by you")
            self.store.save_history()

    def refile(self, entry, folder):
        with self.busy:
            target = move(entry["to"], real_folder(entry["client"], folder))
            entry.update(to=str(target), folder=folder, why="moved by you")
            self.store.save_history()
