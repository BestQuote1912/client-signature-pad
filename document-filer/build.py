"""Packs the app into one file: python build.py <where to save it>"""
import sys
from pathlib import Path

here = Path(__file__).parent
out = (here / "installer.bat").read_text("utf-8").rstrip("\n") + "\n"
for name in ("app.py", "engine.py", "rules.py", "requirements.txt"):
    out += "\n#=FILE %s\n%s" % (name, (here / name).read_text("utf-8"))
Path(sys.argv[1]).write_text(out, "utf-8", newline="\r\n")      # cmd needs Windows line endings
