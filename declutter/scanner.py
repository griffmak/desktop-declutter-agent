from pathlib import Path

from declutter.privacy_filter import is_sensitive

OS_METADATA_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}


def scan(directory) -> list[dict]:
    directory = Path(directory)
    manifest = []
    for entry in sorted(directory.iterdir(), key=lambda p: p.name):
        if entry.is_symlink():
            continue
        if entry.name in OS_METADATA_NAMES:
            continue
        if not entry.is_file():
            continue
        stat = entry.stat()
        manifest.append({
            "src_path": str(entry),
            "name": entry.name,
            "ext": entry.suffix.lower(),
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "manual_only": is_sensitive(entry.name),
        })
    return manifest
