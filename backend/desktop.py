"""Give the portable edition its own browser profile and window."""
import os
from pathlib import Path
import subprocess
import webbrowser
from .config import STATE


def show(base, server):
    for vendor in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for key in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            root = os.getenv(key)
            if not root or not (exe := Path(root)/vendor).is_file():
                continue
            try:
                proc = subprocess.Popen([str(exe), "--app="+base+"/", "--no-first-run",
                                         "--no-default-browser-check", "--user-data-dir="+str(STATE/"browser")])
                proc.wait()
                server.should_exit = True
                return
            except OSError:
                continue
    webbrowser.open(base+"/")
