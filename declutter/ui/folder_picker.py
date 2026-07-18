def _real_dialog() -> str:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return filedialog.askdirectory()
    finally:
        root.destroy()


def pick_folder(dialog_fn=None) -> str | None:
    dialog_fn = dialog_fn or _real_dialog
    selected = dialog_fn()
    return selected or None
