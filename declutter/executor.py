import hashlib
import json
import os
import shutil
from pathlib import Path


def _checksum(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _unique_dest(dest_folder: Path, filename: str) -> Path:
    dest_folder.mkdir(parents=True, exist_ok=True)
    candidate = dest_folder / filename
    if not candidate.exists():
        return candidate
    stem, ext = os.path.splitext(filename)
    n = 1
    while True:
        candidate = dest_folder / f"{stem} ({n}){ext}"
        if not candidate.exists():
            return candidate
        n += 1


def apply_plan(plan: list[dict], target_dir, undo_log_path) -> None:
    target_dir = Path(target_dir)
    target_dir_resolved = target_dir.resolve()
    with open(undo_log_path, "a") as log:
        for item in plan:
            src = Path(item["src_path"])
            dest_folder = target_dir / item["dest_folder"]
            entry = {"src_path": str(src), "dest_folder": str(dest_folder)}

            if not src.exists():
                entry["status"] = "skipped"
                entry["reason"] = "source missing at apply time"
                log.write(json.dumps(entry) + "\n")
                log.flush()
                continue

            # dest_folder comes from plan.json (LLM output, hand-editable by the
            # user) — reject "../" segments that would resolve outside target_dir
            # before touching the filesystem.
            if not dest_folder.resolve().is_relative_to(target_dir_resolved):
                entry["status"] = "skipped"
                entry["reason"] = "dest_folder escapes target directory"
                log.write(json.dumps(entry) + "\n")
                log.flush()
                continue

            dest = _unique_dest(dest_folder, src.name)
            try:
                same_fs = os.stat(src).st_dev == os.stat(target_dir).st_dev
                if same_fs:
                    os.rename(src, dest)
                else:
                    src_checksum = _checksum(src)
                    shutil.copy2(src, dest)
                    if _checksum(dest) != src_checksum:
                        dest.unlink(missing_ok=True)
                        raise OSError(f"checksum mismatch copying {src} to {dest}")
                    src.unlink()
                entry["dest_path"] = str(dest)
                entry["status"] = "done"
            except OSError as exc:
                entry["status"] = "failed"
                entry["reason"] = str(exc)

            log.write(json.dumps(entry) + "\n")
            log.flush()


def undo(undo_log_path) -> None:
    entries = []
    with open(undo_log_path) as log:
        for line in log:
            line = line.strip()
            if line:
                entries.append(json.loads(line))

    for entry in reversed(entries):
        if entry["status"] != "done":
            continue
        dest = Path(entry["dest_path"])
        src = Path(entry["src_path"])
        if not dest.exists():
            continue
        src.parent.mkdir(parents=True, exist_ok=True)
        same_fs = os.stat(dest).st_dev == os.stat(src.parent).st_dev
        if same_fs:
            os.rename(dest, src)
        else:
            checksum = _checksum(dest)
            shutil.copy2(dest, src)
            if _checksum(src) != checksum:
                raise OSError(f"checksum mismatch restoring {dest} to {src}")
            dest.unlink()
