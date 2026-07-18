import tempfile
from pathlib import Path


def new_session_paths() -> dict:
    tmp_dir = Path(tempfile.mkdtemp(prefix="declutter_ui_"))
    return {
        "tmp_dir": tmp_dir,
        "plan_path": tmp_dir / "plan.json",
        "undo_log_path": tmp_dir / "undo.jsonl",
    }
