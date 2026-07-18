import os
from declutter.scanner import scan


def test_scans_regular_files(tmp_path):
    (tmp_path / "notes.txt").write_text("hello")
    (tmp_path / "photo.jpg").write_bytes(b"fakejpegdata")

    manifest = scan(tmp_path)

    names = sorted(m["name"] for m in manifest)
    assert names == ["notes.txt", "photo.jpg"]


def test_excludes_os_metadata_files(tmp_path):
    (tmp_path / ".DS_Store").write_text("junk")
    (tmp_path / "Thumbs.db").write_text("junk")
    (tmp_path / "real_file.txt").write_text("data")

    manifest = scan(tmp_path)

    names = [m["name"] for m in manifest]
    assert names == ["real_file.txt"]


def test_excludes_symlinks(tmp_path):
    real = tmp_path / "real.txt"
    real.write_text("data")
    link = tmp_path / "link.txt"
    os.symlink(real, link)

    manifest = scan(tmp_path)

    names = [m["name"] for m in manifest]
    assert names == ["real.txt"]


def test_excludes_subdirectories(tmp_path):
    (tmp_path / "subdir").mkdir()
    (tmp_path / "file.txt").write_text("data")

    manifest = scan(tmp_path)

    names = [m["name"] for m in manifest]
    assert names == ["file.txt"]


def test_routes_sensitive_filenames_to_manual_only(tmp_path):
    (tmp_path / "2024_Tax_Return.pdf").write_text("data")
    (tmp_path / "vacation.jpg").write_text("data")

    manifest = scan(tmp_path)

    by_name = {m["name"]: m for m in manifest}
    assert by_name["2024_Tax_Return.pdf"]["manual_only"] is True
    assert by_name["vacation.jpg"]["manual_only"] is False


def test_manifest_includes_metadata_fields(tmp_path):
    (tmp_path / "file.txt").write_text("hello world")

    manifest = scan(tmp_path)

    entry = manifest[0]
    assert entry["src_path"] == str(tmp_path / "file.txt")
    assert entry["ext"] == ".txt"
    assert entry["size"] > 0
    assert isinstance(entry["mtime"], float)
