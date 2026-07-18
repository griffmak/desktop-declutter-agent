import json
from unittest.mock import patch

import pytest

from declutter.cli import main


def test_scan_prints_summary(tmp_path, capsys):
    (tmp_path / "a.txt").write_text("A")
    (tmp_path / "2024_Tax_Return.pdf").write_text("T")

    main(["scan", str(tmp_path)])

    out = capsys.readouterr().out
    assert "2 files" in out
    assert "1 eligible" in out
    assert "1 routed to manual review" in out
    assert "MANUAL REVIEW" in out


def test_apply_without_yes_previews_and_does_not_apply(tmp_path, capsys):
    plan_data = {"plan": [{"src_path": str(tmp_path / "a.txt"), "src_name": "a.txt",
                            "dest_folder": "Docs"}]}
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan_data))
    (tmp_path / "a.txt").write_text("A")

    with patch("declutter.cli.executor.apply_plan") as mock_apply:
        main(["apply", str(plan_file), str(tmp_path)])
        mock_apply.assert_not_called()

    out = capsys.readouterr().out
    assert "--yes" in out
    assert (tmp_path / "a.txt").exists()


def test_apply_with_yes_calls_executor(tmp_path):
    plan_data = {"plan": [{"src_path": str(tmp_path / "a.txt"), "src_name": "a.txt",
                            "dest_folder": "Docs"}]}
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan_data))
    undo_log = tmp_path / "undo.jsonl"

    with patch("declutter.cli.executor.apply_plan") as mock_apply:
        main(["apply", str(plan_file), str(tmp_path), "--yes",
              "--undo-log", str(undo_log)])
        mock_apply.assert_called_once_with(
            plan_data["plan"], str(tmp_path), str(undo_log)
        )


def test_apply_with_missing_plan_file_shows_clear_error(tmp_path, capsys):
    missing_file = tmp_path / "does_not_exist.json"

    with pytest.raises(SystemExit):
        main(["apply", str(missing_file), str(tmp_path)])

    out = capsys.readouterr().out
    assert "not found" in out.lower()


def test_apply_with_malformed_json_shows_clear_error(tmp_path, capsys):
    plan_file = tmp_path / "plan.json"
    plan_file.write_text("not json")

    with pytest.raises(SystemExit):
        main(["apply", str(plan_file), str(tmp_path)])

    out = capsys.readouterr().out
    assert "not valid json" in out.lower()


def test_apply_with_missing_plan_key_shows_clear_error(tmp_path, capsys):
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps({"wrong_key": []}))

    with pytest.raises(SystemExit):
        main(["apply", str(plan_file), str(tmp_path)])

    out = capsys.readouterr().out
    assert "plan" in out.lower()


def test_undo_calls_executor_undo(tmp_path):
    log_path = tmp_path / "undo.jsonl"
    log_path.write_text("")

    with patch("declutter.cli.executor.undo") as mock_undo:
        main(["undo", str(log_path)])
        mock_undo.assert_called_once_with(str(log_path))


def test_plan_writes_output_and_warns_on_non_convergence(tmp_path, capsys):
    (tmp_path / "a.txt").write_text("A")

    fake_result = type("R", (), {
        "plan": [{"src_path": str(tmp_path / "a.txt"), "dest_folder": "Docs"}],
        "metrics": {"score": 0.4, "passes_threshold": False},
        "critic_score": 0.3,
        "passes": 3,
        "converged": False,
    })()

    with patch("declutter.cli._make_client", return_value=object()), \
         patch("declutter.cli.planner.run", return_value=fake_result):
        main(["plan", str(tmp_path), "--out", str(tmp_path / "plan.json")])

    out = capsys.readouterr().out
    assert "did not converge" in out.lower()
    written = json.loads((tmp_path / "plan.json").read_text())
    assert written["converged"] is False
