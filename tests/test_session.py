from declutter.ui.session import new_session_paths


def test_returns_paths_inside_a_real_temp_dir():
    paths = new_session_paths()
    assert paths["tmp_dir"].is_dir()
    assert paths["plan_path"].parent == paths["tmp_dir"]
    assert paths["undo_log_path"].parent == paths["tmp_dir"]
    assert paths["plan_path"].name == "plan.json"
    assert paths["undo_log_path"].name == "undo.jsonl"


def test_each_call_gets_its_own_directory():
    first = new_session_paths()
    second = new_session_paths()
    assert first["tmp_dir"] != second["tmp_dir"]
