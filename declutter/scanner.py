from pathlib import Path

from declutter.privacy_filter import is_sensitive

OS_METADATA_NAMES = {".ds_store", "thumbs.db", "desktop.ini", ".localized"}


def _is_os_metadata(name: str) -> bool:
    if name.lower() in OS_METADATA_NAMES:
        return True
    return name.startswith("._")  # macOS AppleDouble sidecar files


def scan(directory) -> list[dict]:
    directory = Path(directory)
    if not directory.exists():
        raise FileNotFoundError(f"{directory} does not exist")
    if not directory.is_dir():
        raise NotADirectoryError(f"{directory} is not a directory")

    manifest = []
    for entry in sorted(directory.iterdir(), key=lambda p: p.name):
        try:
            if entry.is_symlink():
                continue
            if _is_os_metadata(entry.name):
                continue
            if not entry.is_file():
                continue
            stat = entry.stat()
        except OSError:
            # file vanished or became inaccessible between listing and stat
            continue
        manifest.append({
            "src_path": str(entry),
            "name": entry.name,
            "ext": entry.suffix.lower(),
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "manual_only": is_sensitive(entry.name),
        })
    return manifest
