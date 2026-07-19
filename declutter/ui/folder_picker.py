import subprocess
import sys

_DIALOG_SCRIPT = (
    "import tkinter as tk\n"
    "from tkinter import filedialog\n"
    "root = tk.Tk()\n"
    "root.withdraw()\n"
    "root.attributes('-topmost', True)\n"
    "print(filedialog.askdirectory())\n"
    "root.destroy()\n"
)


def _real_dialog(run_fn=subprocess.run) -> str:
    result = run_fn([sys.executable, "-c", _DIALOG_SCRIPT], capture_output=True, text=True)
    return result.stdout.strip()


def pick_folder(dialog_fn=None) -> str | None:
    dialog_fn = dialog_fn or _real_dialog
    selected = dialog_fn()
    return selected or None
