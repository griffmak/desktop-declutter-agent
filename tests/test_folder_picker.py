from declutter.ui.folder_picker import pick_folder, _real_dialog


def test_returns_path_when_a_folder_is_chosen():
    assert pick_folder(dialog_fn=lambda: "/Users/x/Desktop") == "/Users/x/Desktop"


def test_returns_none_when_dialog_is_cancelled():
    assert pick_folder(dialog_fn=lambda: "") is None


def test_real_dialog_runs_the_picker_in_a_subprocess():
    calls = []

    class FakeResult:
        stdout = "/Users/x/Documents\n"

    def fake_run(cmd, capture_output, text):
        calls.append(cmd)
        return FakeResult()

    result = _real_dialog(run_fn=fake_run)

    assert result == "/Users/x/Documents"
    assert len(calls) == 1
    # first arg is the interpreter, must not call tkinter in *this* process
    assert calls[0][0] == __import__("sys").executable
    assert "tkinter" in calls[0][2]


def test_real_dialog_returns_empty_string_when_subprocess_prints_nothing():
    class FakeResult:
        stdout = "\n"

    result = _real_dialog(run_fn=lambda cmd, capture_output, text: FakeResult())

    assert result == ""
