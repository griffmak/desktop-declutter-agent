from declutter.ui.folder_picker import pick_folder


def test_returns_path_when_a_folder_is_chosen():
    assert pick_folder(dialog_fn=lambda: "/Users/x/Desktop") == "/Users/x/Desktop"


def test_returns_none_when_dialog_is_cancelled():
    assert pick_folder(dialog_fn=lambda: "") is None
