import os

import pytest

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


def test_excludes_case_variant_and_appledouble_metadata_files(tmp_path):
    (tmp_path / ".ds_store").write_text("junk")
    (tmp_path / "THUMBS.DB").write_text("junk")
    (tmp_path / "._resource_fork.txt").write_text("junk")
    (tmp_path / ".localized").write_text("junk")
    (tmp_path / "real_file.txt").write_text("data")

    manifest = scan(tmp_path)

    names = [m["name"] for m in manifest]
    assert names == ["real_file.txt"]


def test_raises_clear_error_for_missing_directory(tmp_path):
    missing = tmp_path / "does-not-exist"
    with pytest.raises(FileNotFoundError):
        scan(missing)


def test_raises_clear_error_for_file_instead_of_directory(tmp_path):
    file_path = tmp_path / "not_a_dir.txt"
    file_path.write_text("data")
    with pytest.raises(NotADirectoryError):
        scan(file_path)


def test_skips_file_that_disappears_during_scan(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("A")
    (tmp_path / "b.txt").write_text("B")

    real_stat = os.stat
    call_count = {"a.txt": 0}

    def flaky_stat(path, *args, **kwargs):
        if os.path.basename(str(path)) == "a.txt":
            call_count["a.txt"] += 1
            if call_count["a.txt"] == 2:
                raise FileNotFoundError("vanished between listing and stat")
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", flaky_stat)

    manifest = scan(tmp_path)

    names = [m["name"] for m in manifest]
    assert names == ["b.txt"]
