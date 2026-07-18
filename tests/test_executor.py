import json
import os
from pathlib import Path

import pytest

from declutter.executor import apply_plan, undo


def _plan(pairs, base):
    # pairs: list of (filename, dest_folder)
    return [{"src_path": str(base / name), "src_name": name, "dest_folder": folder}
            for name, folder in pairs]


def test_applies_plan_and_moves_files(tmp_path):
    (tmp_path / "a.txt").write_text("A")
    (tmp_path / "b.txt").write_text("B")
    plan = _plan([("a.txt", "Docs"), ("b.txt", "Photos")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    assert (tmp_path / "Docs" / "a.txt").read_text() == "A"
    assert (tmp_path / "Photos" / "b.txt").read_text() == "B"
    assert not (tmp_path / "a.txt").exists()


def test_writes_append_only_undo_log(tmp_path):
    (tmp_path / "a.txt").write_text("A")
    plan = _plan([("a.txt", "Docs")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    lines = log_path.read_text().strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["status"] == "done"
    assert entry["dest_path"] == str(tmp_path / "Docs" / "a.txt")


def test_auto_suffixes_destination_collision(tmp_path):
    (tmp_path / "Docs").mkdir()
    (tmp_path / "Docs" / "a.txt").write_text("EXISTING")
    (tmp_path / "a.txt").write_text("NEW")
    plan = _plan([("a.txt", "Docs")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    assert (tmp_path / "Docs" / "a.txt").read_text() == "EXISTING"
    assert (tmp_path / "Docs" / "a (1).txt").read_text() == "NEW"


def test_merges_into_existing_destination_folder(tmp_path):
    (tmp_path / "Docs").mkdir()
    (tmp_path / "Docs" / "old.txt").write_text("OLD")
    (tmp_path / "a.txt").write_text("NEW")
    plan = _plan([("a.txt", "Docs")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    assert (tmp_path / "Docs" / "old.txt").read_text() == "OLD"
    assert (tmp_path / "Docs" / "a.txt").read_text() == "NEW"


def test_skips_missing_source_and_logs_it(tmp_path):
    plan = _plan([("missing.txt", "Docs")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    lines = log_path.read_text().strip().splitlines()
    entry = json.loads(lines[0])
    assert entry["status"] == "skipped"


def test_undo_restores_original_state(tmp_path):
    (tmp_path / "a.txt").write_text("A")
    (tmp_path / "b.txt").write_text("B")
    plan = _plan([("a.txt", "Docs"), ("b.txt", "Photos")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)
    undo(log_path)

    assert (tmp_path / "a.txt").read_text() == "A"
    assert (tmp_path / "b.txt").read_text() == "B"
    assert not (tmp_path / "Docs").exists() or not any((tmp_path / "Docs").iterdir())


def test_rejects_dest_folder_that_escapes_target_dir(tmp_path):
    (tmp_path / "a.txt").write_text("A")
    outside = tmp_path.parent / "outside_declutter_test"
    plan = [{"src_path": str(tmp_path / "a.txt"), "src_name": "a.txt",
             "dest_folder": f"../{outside.name}"}]
    log_path = tmp_path / "undo.jsonl"

    apply_plan(plan, tmp_path, log_path)

    lines = log_path.read_text().strip().splitlines()
    entry = json.loads(lines[0])
    assert entry["status"] == "skipped"
    assert "escapes" in entry["reason"]
    assert (tmp_path / "a.txt").exists()
    assert not outside.exists()


def test_partial_failure_leaves_accurate_log_and_undo_only_reverts_done(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("A")
    (tmp_path / "b.txt").write_text("B")
    plan = _plan([("a.txt", "Docs"), ("b.txt", "Photos")], tmp_path)
    log_path = tmp_path / "undo.jsonl"

    real_rename = os.rename
    call_count = {"n": 0}

    def flaky_rename(src, dst):
        call_count["n"] += 1
        if call_count["n"] == 2:
            raise OSError("simulated failure")
        return real_rename(src, dst)

    monkeypatch.setattr("declutter.executor.os.rename", flaky_rename)

    apply_plan(plan, tmp_path, log_path)

    lines = [json.loads(line) for line in log_path.read_text().strip().splitlines()]
    statuses = {Path(e["src_path"]).name: e["status"] for e in lines}
    assert statuses["a.txt"] == "done"
    assert statuses["b.txt"] == "failed"
    # b.txt was never moved since rename failed atomically
    assert (tmp_path / "b.txt").exists()

    undo(log_path)
    assert (tmp_path / "a.txt").read_text() == "A"
