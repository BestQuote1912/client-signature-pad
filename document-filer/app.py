"""BestQuote Document Filer: the window."""
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

import engine
from rules import MISC, RULES

NAME = "BestQuote Document Filer"
HOME = Path(__file__).resolve().parent
DATA = Path(os.environ.get("FILER_DATA") or HOME / "data")
EVERY = 10          # seconds between looks


def shortcut(folder, on, extra=""):
    """Add or remove a shortcut. folder is a Windows special folder: Desktop, Programs or Startup."""
    if sys.platform != "win32":
        return
    env = dict(os.environ, F_EXE=str(Path(sys.executable).with_name("pythonw.exe")), F_APP=str(HOME / "app.py"),
               F_DIR=str(HOME), F_NAME=NAME, F_WHERE=folder, F_EXTRA=extra)
    make = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($p);$s.TargetPath=$env:F_EXE;"
            "$s.Arguments='\"'+$env:F_APP+'\" '+$env:F_EXTRA;$s.WorkingDirectory=$env:F_DIR;"
            "$s.IconLocation=\"$env:SystemRoot\\System32\\imageres.dll,-1023\";$s.Save()")
    gone = "if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p}"
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "$p=Join-Path ([Environment]::GetFolderPath($env:F_WHERE)) ($env:F_NAME+'.lnk');" + (make if on else gone)],
                   env=env, check=True, creationflags=0x08000000)


def only_copy():
    """True if no other copy is running. The open file is the lock and lasts as long as the app."""
    global _lock
    DATA.mkdir(parents=True, exist_ok=True)
    _lock = open(DATA / "running.lock", "a+")
    try:
        if sys.platform == "win32":
            import msvcrt
            _lock.seek(0)
            msvcrt.locking(_lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


class App(tk.Tk):
    def __init__(self, hidden=False):
        super().__init__()
        self.title(NAME)
        self.geometry("1040x640")
        self.minsize(980, 480)
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Treeview", rowheight=26)
        style.configure("Big.TLabel", font=("Segoe UI", 15, "bold"))
        self.option_add("*Font", ("Segoe UI", 10))
        self.store = engine.Store(DATA)
        self.filer = engine.Filer(self.store)
        self.events = queue.Queue()
        self.wake = threading.Event()
        self.build()
        self.refresh()
        self.protocol("WM_DELETE_WINDOW", self.close)
        if hidden:
            self.iconify()
        threading.Thread(target=self.watch, daemon=True).start()
        self.after(300, self.poll)

    # ---- layout
    def build(self):
        top = ttk.Frame(self, padding=(16, 14, 16, 6))
        top.pack(fill="x")
        self.state_label = ttk.Label(top, style="Big.TLabel")
        self.state_label.pack(anchor="w")
        self.detail = ttk.Label(top, foreground="#555555")
        self.detail.pack(anchor="w", pady=(2, 0))

        bar = ttk.Frame(self, padding=(16, 6))
        bar.pack(fill="x")
        ttk.Button(bar, text="New client...", command=self.new_client).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Choose folder to watch...", command=self.choose).pack(side="left")
        self.pause_button = ttk.Button(bar, command=self.pause)
        self.pause_button.pack(side="left", padx=6)
        ttk.Button(bar, text="Tidy an existing client...", command=self.tidy).pack(side="left")
        ttk.Button(bar, text="Filing words...", command=self.words).pack(side="left", padx=6)
        self.startup = tk.BooleanVar(value=self.store.settings.get("startup", True))
        ttk.Checkbutton(bar, text="Start with Windows", variable=self.startup, command=self.set_startup).pack(side="right")

        # The bottom bar is packed before the list so it stays visible in a short window.
        low = ttk.Frame(self, padding=(16, 6, 16, 14))
        low.pack(side="bottom", fill="x")
        ttk.Label(low, text="Select a file above, then:").pack(side="left")
        ttk.Button(low, text="Move to another folder...", command=self.refile).pack(side="left", padx=6)
        ttk.Button(low, text="Put back", command=self.undo).pack(side="left")
        ttk.Button(low, text="Show in folder", command=self.show).pack(side="left", padx=6)
        self.only_misc = tk.BooleanVar()
        ttk.Checkbutton(low, text="Only show Misc", variable=self.only_misc, command=self.refresh).pack(side="right")

        mid = ttk.Frame(self, padding=(16, 4))
        mid.pack(fill="both", expand=True)
        self.table = self.make_table(mid, (("when", "Filed", 120), ("client", "Client", 170), ("file", "Document", 250),
                                           ("folder", "Subfolder", 170), ("why", "Why", 280)))
        self.table.tag_configure("misc", foreground="#a04a00")
        self.table.bind("<Double-1>", lambda e: self.show())

    @staticmethod
    def make_table(parent, columns):
        t = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for key, text, width in columns:
            t.heading(key, text=text, anchor="w")
            t.column(key, width=width, anchor="w", stretch=key in ("file", "why"))
        scroll = ttk.Scrollbar(parent, command=t.yview)
        t.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        t.pack(fill="both", expand=True)
        return t

    def refresh(self, problem=""):
        s = self.store.settings
        if problem:
            head, text = "Problem", problem
        elif not s["root"]:
            head, text = "Not set up yet", "Click \"Choose folder to watch\" and pick your Clients folder."
        elif s["paused"]:
            head, text = "Paused", s["root"]
        else:
            count = "" if s["single"] or not self.filer.clients else " (%d client folders)" % self.filer.clients
            head, text = "Watching for new documents", s["root"] + count
        self.state_label.config(text=head)
        self.detail.config(text=text)
        self.pause_button.config(text="Resume" if s["paused"] else "Pause")
        keep = self.table.selection()
        self.table.delete(*self.table.get_children())
        for i in range(len(self.store.history) - 1, -1, -1):
            e = self.store.history[i]
            if self.only_misc.get() and e["folder"] != MISC:
                continue
            when = e["when"][8:10] + "/" + e["when"][5:7] + "  " + e["when"][11:16]
            self.table.insert("", "end", iid=e["when"] + "|" + str(i), tags=("misc",) if e["folder"] == MISC else (),
                              values=(when, os.path.basename(e["client"]), os.path.basename(e["to"]), e["folder"], e["why"]))
        if keep and self.table.exists(keep[0]):
            self.table.selection_set(keep[0])

    # ---- background
    def watch(self):
        while True:
            try:
                moved = self.filer.scan()
                self.events.put(("scan", moved))
            except Exception as e:
                self.events.put(("problem", str(e) or type(e).__name__))
            self.wake.wait(EVERY)
            self.wake.clear()

    def poll(self):
        last = None
        while not self.events.empty():
            kind, data = self.events.get()
            if kind == "call":
                data()
            else:
                last = (kind, data)
        if last:
            clients = self.filer.clients
            if last[0] == "problem" or last[1] or getattr(self, "_shown", None) != clients or self.state_label["text"] == "Problem":
                self.refresh(last[1] if last[0] == "problem" else "")
                self._shown = clients
        for flag, act in (("show.flag", self.bring_up), ("stop.flag", self.quit)):
            if (DATA / flag).exists():
                (DATA / flag).unlink()
                act()
        self.after(500, self.poll)

    def bring_up(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def background(self, work, then):
        """Run work off the window thread, then hand the result back to it."""
        def go():
            try:
                result = work()
                self.events.put(("call", lambda: then(result)))
            except Exception as e:
                message = str(e) or type(e).__name__
                self.events.put(("call", lambda: messagebox.showerror(NAME, message)))
        threading.Thread(target=go, daemon=True).start()

    # ---- buttons
    def choose(self):
        guess = self.store.settings["root"]
        if not guess:
            guess = os.path.join(os.environ.get("OneDriveCommercial") or os.environ.get("OneDrive") or str(Path.home()), "Clients")
        root = filedialog.askdirectory(title="Pick your Clients folder, or one client's folder", mustexist=True,
                                       initialdir=guess if os.path.isdir(guess) else str(Path.home()))
        if not root:
            return
        root = os.path.normpath(root)
        if engine.is_template(root):
            messagebox.showinfo(NAME, "That's your blank template, which should stay empty. Pick the Clients folder that holds it.")
            return
        known = {f.lower() for f in RULES} | {MISC.lower()}
        single = sum(s.strip().lower() in known for s in engine.subfolders(root)) >= 2

        def done(result):
            folders, loose = result
            self.refresh()
            self.wake.set()
            text = "Watching %s.\n\n" % ("this client's folder" if single else "%d client folders" % folders)
            text += "New documents dropped into a client's folder will be filed within about 30 seconds."
            if loose:
                text += "\n\n%d documents already lying loose will be left alone. Use \"Tidy an existing client\" to file those." % loose
            messagebox.showinfo(NAME, text)
        self.detail.config(text="Looking through the folder...")
        self.background(lambda: self.filer.start_watching(root, single), done)

    def new_client(self):
        if not self.store.settings["root"] or self.store.settings["single"]:
            messagebox.showinfo(NAME, "First pick your Clients folder, so the app knows where new clients go.")
            self.choose()
            return
        win = self.dialog("New client", "440x170")
        ttk.Label(win, text="Client's name, as you want it on the folder:").pack(anchor="w", padx=16, pady=(16, 4))
        box = ttk.Entry(win)
        box.pack(fill="x", padx=16)
        problem = ttk.Label(win, foreground="#b00020", wraplength=400)
        problem.pack(anchor="w", padx=16, pady=4)
        low = ttk.Frame(win, padding=12)
        low.pack(side="bottom", fill="x")

        def done(result):
            folder, failed = result
            self.refresh()
            self.detail.config(text="Created %s. Drop documents into it and they'll be filed." % folder)
            if sys.platform == "win32":
                os.startfile(folder)
            if failed:
                messagebox.showwarning(NAME, "The folder is ready, but I couldn't put the client's name inside:\n\n%s\n\n"
                                             "Check these before you use them. They may still show another client's details."
                                       % "\n".join(failed))

        def go(_=None):
            try:
                name = engine.check_client_name(box.get())
                if os.path.exists(os.path.join(self.store.settings["root"], name)):
                    raise ValueError("There's already a client folder called %s." % name)
            except ValueError as e:
                problem.config(text=str(e))
                return
            win.destroy()
            self.detail.config(text="Creating %s..." % name)
            self.background(lambda: self.filer.new_client(name), done)
        ttk.Button(low, text="Create", command=go).pack(side="right")
        ttk.Button(low, text="Cancel", command=win.destroy).pack(side="right", padx=6)
        box.bind("<Return>", go)
        box.focus_set()

    def pause(self):
        self.store.settings["paused"] = not self.store.settings["paused"]
        self.store.save_settings()
        self.refresh()
        self.wake.set()

    def set_startup(self):
        on = self.startup.get()
        try:
            shortcut("Startup", on, "--background")
        except Exception as e:
            self.startup.set(not on)
            messagebox.showerror(NAME, "Windows wouldn't allow that: %s" % e)
            return
        self.store.settings["startup"] = on
        self.store.save_settings()

    def selected(self):
        pick = self.table.selection()
        if not pick:
            messagebox.showinfo(NAME, "Click a file in the list first.")
            return None
        when, i = pick[0].rsplit("|", 1)
        matches = [e for e in self.store.history if e["when"] == when]
        i = int(i)
        if i < len(self.store.history) and self.store.history[i]["when"] == when:
            return self.store.history[i]
        return matches[0] if matches else None

    def show(self):
        e = self.selected()
        if e and sys.platform == "win32":
            if os.path.exists(e["to"]):
                subprocess.Popen('explorer /select,"%s"' % e["to"])
            else:
                messagebox.showinfo(NAME, "That file has since been moved or renamed.")

    def undo(self):
        e = self.selected()
        if e:
            self.background(lambda: self.filer.undo(e), lambda _: self.refresh())

    def refile(self):
        e = self.selected()
        if not e:
            return
        folders = sorted({*engine.subfolders(e["client"]), *RULES, MISC}, key=str.lower)
        win = self.dialog("Move to another folder", "360x480")
        ttk.Label(win, text=os.path.basename(e["to"]), wraplength=320).pack(anchor="w", padx=14, pady=(12, 6))
        low = ttk.Frame(win, padding=12)
        low.pack(side="bottom", fill="x")
        box = tk.Listbox(win, activestyle="none")
        box.pack(fill="both", expand=True, padx=14)
        for f in folders:
            box.insert("end", f)

        def go():
            if not box.curselection():
                return
            folder = folders[box.curselection()[0]]
            win.destroy()

            def done(_):
                self.refresh()
                if folder != MISC:
                    self.teach(folder)
            self.background(lambda: self.filer.refile(e, folder), done)
        ttk.Button(low, text="Move", command=go).pack(side="right")
        ttk.Button(low, text="Cancel", command=win.destroy).pack(side="right", padx=6)
        box.bind("<Double-1>", lambda _: go())

    def teach(self, folder):
        words = simpledialog.askstring(NAME, "Moved to %s.\n\nTo file similar documents there next time, type a phrase that "
                                       "appears in them or in their filename.\nLeave it blank to skip." % folder, parent=self)
        if words and words.strip():
            own = self.store.settings["own_words"].setdefault(folder, [])
            if words.strip() not in own:
                own.append(words.strip())
            self.store.save_settings()

    def dialog(self, title, size):
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry(size)
        win.transient(self)
        win.grab_set()
        return win

    def words(self):
        win = self.dialog("Filing words", "760x520")
        own = self.store.settings["own_words"]
        folders = sorted({*RULES, *own}, key=str.lower)
        low = ttk.Frame(win, padding=12)
        low.pack(side="bottom", fill="x")
        box = tk.Listbox(win, activestyle="none", width=28, exportselection=False)
        box.pack(side="left", fill="y", padx=(14, 8), pady=(14, 0))
        for f in folders:
            box.insert("end", f)
        right = ttk.Frame(win)
        right.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=(14, 0))
        ttk.Label(right, text="Your own words, one per line. These win over the built-in ones.").pack(anchor="w")
        mine = tk.Text(right, height=9, wrap="word")
        mine.pack(fill="x", pady=(4, 10))
        ttk.Label(right, text="Built-in words").pack(anchor="w")
        built = tk.Text(right, wrap="word", background="#f3f3f3", relief="flat")
        built.pack(fill="both", expand=True, pady=(4, 0))
        current = [None]

        def keep():
            if current[0]:
                lines = [x.strip() for x in mine.get("1.0", "end").splitlines() if x.strip()]
                if lines:
                    own[current[0]] = lines
                else:
                    own.pop(current[0], None)

        def pick(_=None):
            keep()
            current[0] = folders[box.curselection()[0]]
            mine.delete("1.0", "end")
            mine.insert("1.0", "\n".join(own.get(current[0], [])))
            r = RULES.get(current[0], {})
            built.config(state="normal")
            built.delete("1.0", "end")
            built.insert("1.0", "Main phrases: " + ", ".join(r.get("strong", [])) + "\n\nIn the filename: " +
                         ", ".join(r.get("name", [])) + "\n\nSupporting words: " + ", ".join(r.get("hint", [])))
            built.config(state="disabled")

        def save():
            keep()
            self.store.save_settings()
            win.destroy()
        box.bind("<<ListboxSelect>>", pick)
        box.selection_set(0)
        pick()
        ttk.Button(low, text="Save", command=save).pack(side="right")

    def tidy(self):
        start = self.store.settings["root"]
        client = filedialog.askdirectory(title="Pick the client's folder to tidy", mustexist=True,
                                         initialdir=start if os.path.isdir(start) else str(Path.home()))
        if not client:
            return
        client = os.path.normpath(client)
        if engine.is_template(client):
            messagebox.showinfo(NAME, "That's your blank template, so there's nothing to tidy.")
            return
        files = self.filer._loose(client)
        if not files:
            messagebox.showinfo(NAME, "There are no loose documents in %s." % os.path.basename(client))
            return
        self.detail.config(text="Reading %d documents in %s..." % (len(files), os.path.basename(client)))

        def work():
            out = []
            for p in files:
                try:
                    out.append((p, *self.filer.suggest(p, client)))
                except OSError:
                    pass
            return out
        self.background(work, lambda plan: self.tidy_plan(client, plan))

    def tidy_plan(self, client, plan):
        self.refresh()
        win = self.dialog("Tidy " + os.path.basename(client), "860x480")
        ttk.Label(win, text="Nothing has moved yet. Click a row to untick it, then press Move.").pack(anchor="w", padx=14, pady=(12, 6))
        low = ttk.Frame(win, padding=12)
        low.pack(side="bottom", fill="x")
        mid = ttk.Frame(win, padding=(14, 0))
        mid.pack(fill="both", expand=True)
        table = self.make_table(mid, (("on", "Move", 50), ("file", "Document", 280), ("folder", "To", 190), ("why", "Why", 280)))
        ticked = set(range(len(plan)))
        for i, (p, folder, why) in enumerate(plan):
            table.insert("", "end", iid=str(i), values=("✔", os.path.basename(p), folder, why))

        def flip(event):
            row = table.identify_row(event.y)
            if row:
                ticked.symmetric_difference_update({int(row)})
                table.set(row, "on", "✔" if int(row) in ticked else "")
        table.bind("<Button-1>", flip)

        def go():
            win.destroy()

            def work():
                failed = []
                for i in sorted(ticked):
                    p, folder, why = plan[i]
                    try:
                        self.filer.file_one(p, client, folder, why)
                    except OSError:
                        failed.append(os.path.basename(p))
                return failed

            def done(failed):
                self.refresh()
                if failed:
                    messagebox.showwarning(NAME, "These couldn't be moved, probably because they're open:\n\n" + "\n".join(failed))
            self.background(work, done)
        ttk.Button(low, text="Move", command=go).pack(side="right")
        ttk.Button(low, text="Cancel", command=win.destroy).pack(side="right", padx=6)

    def close(self):
        if not self.store.settings["root"] or self.store.settings["paused"] or messagebox.askyesno(
                NAME, "Closing stops the automatic filing until you open the app again.\n\n"
                      "To keep it running, choose No and minimise the window instead.\n\nClose it?", default="no"):
            self.destroy()


def setup():
    """Called by the installer."""
    store = engine.Store(DATA)
    for where in ("Desktop", "Programs"):
        shortcut(where, True)
    shortcut("Startup", store.settings.get("startup", True), "--background")


def main():
    if "--setup" in sys.argv:
        return setup()
    if not only_copy():
        (DATA / "show.flag").touch()
        return
    for flag in ("show.flag", "stop.flag"):
        (DATA / flag).unlink(missing_ok=True)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    App(hidden="--background" in sys.argv).mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        (DATA / "error.txt").write_text(traceback.format_exc(), "utf-8")
        if "--setup" not in sys.argv:       # there's no console, so say so in a window
            messagebox.showerror(NAME, "The app couldn't start:\n\n" + traceback.format_exc()[-600:])
        raise
