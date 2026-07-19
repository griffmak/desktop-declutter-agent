"""
Throwaway validation script -- NOT part of the app.

Reproduces Streamlit's threading model: script/button-callback code runs on
a worker thread, not the main thread. Tests whether spawning tkinter's
folder dialog in its own subprocess (rather than calling it directly)
avoids the "NSWindow should only be instantiated on the main thread!" crash.

Run this yourself in your own Terminal:
    python3 brainstorms/validate_subprocess_tkinter.py

Expected if the fix works: a real native folder-picker dialog pops up.
Choose a folder (or Cancel) -- either way, the script should print a
result and exit cleanly, with NO crash/abort.
"""
import subprocess
import sys
import threading


def worker():
    result = subprocess.run(
        [
            sys.executable, "-c",
            "import tkinter as tk\n"
            "from tkinter import filedialog\n"
            "root = tk.Tk()\n"
            "root.withdraw()\n"
            "root.attributes('-topmost', True)\n"
            "print(filedialog.askdirectory())\n"
            "root.destroy()\n",
        ],
        capture_output=True,
        text=True,
    )
    print("subprocess returncode:", result.returncode)
    print("subprocess stdout:", repr(result.stdout))
    print("subprocess stderr:", result.stderr[-500:] if result.stderr else "(none)")


print("Starting worker thread (mimics Streamlit's script-execution thread)...")
t = threading.Thread(target=worker)
t.start()
t.join()
print("Done. If you saw a real folder dialog and no crash above, the fix works.")
