import pytest

from declutter.fixture_generator import generate_fixture


def test_generates_reproducible_output_with_same_seed(tmp_path):
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    generate_fixture(dir_a, mess_level="medium", seed=42)
    generate_fixture(dir_b, mess_level="medium", seed=42)

    names_a = sorted(p.name for p in dir_a.iterdir())
    names_b = sorted(p.name for p in dir_b.iterdir())
    assert names_a == names_b
    assert len(names_a) > 0


def test_different_seeds_produce_different_output(tmp_path):
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    generate_fixture(dir_a, mess_level="medium", seed=1)
    generate_fixture(dir_b, mess_level="medium", seed=2)

    names_a = sorted(p.name for p in dir_a.iterdir())
    names_b = sorted(p.name for p in dir_b.iterdir())
    assert names_a != names_b


def test_mess_levels_scale_file_count(tmp_path):
    light = tmp_path / "light"
    heavy = tmp_path / "heavy"
    generate_fixture(light, mess_level="light", seed=42)
    generate_fixture(heavy, mess_level="heavy", seed=42)

    assert len(list(light.iterdir())) < len(list(heavy.iterdir()))


def test_includes_sensitive_filenames_for_privacy_filter_testing(tmp_path):
    target = tmp_path / "desktop"
    generate_fixture(target, mess_level="heavy", seed=42)
    names = [p.name.lower() for p in target.iterdir()]
    assert any("tax" in n or "medical" in n or "passport" in n for n in names)


def test_files_have_nonzero_size(tmp_path):
    target = tmp_path / "desktop"
    generate_fixture(target, mess_level="light", seed=42)
    for p in target.iterdir():
        assert p.stat().st_size > 0


def test_raises_clear_error_for_invalid_mess_level(tmp_path):
    with pytest.raises(ValueError):
        generate_fixture(tmp_path / "desktop", mess_level="extreme", seed=1)


def test_clears_existing_directory_contents_before_generating(tmp_path):
    target = tmp_path / "desktop"
    target.mkdir()
    (target / "leftover.txt").write_text("stale")

    generate_fixture(target, mess_level="light", seed=42)

    names = [p.name for p in target.iterdir()]
    assert "leftover.txt" not in names
