import pytest

from play import prompts
from tests.test_prompts import make


def test_save_then_use_switches_the_live_base(tmp_path):
    root = make(tmp_path)
    prompts.save_version("extract", "base", "first", root)
    (root / "extract" / "base" / "plain.md").write_text("Changed.\n")
    prompts.save_version("extract", "base", "second", root)
    assert prompts.versions("extract", "base", root) == ["first", "second"]
    assert prompts.current("extract", "base", root) == "second"
    prompts.use_version("extract", "base", "first", root)
    assert prompts.read("extract", "base", "plain", root) == "Graph it."
    assert prompts.current("extract", "base", root) == "first"


def test_names_are_unique_ignoring_case(tmp_path):
    root = make(tmp_path)
    prompts.save_version("extract", "base", "First", root)
    with pytest.raises(FileExistsError):
        prompts.save_version("extract", "base", "first", root)


@pytest.mark.parametrize("bad", ["", "../x", "_current", "a/b", "x" * 41])
def test_bad_names_are_refused(tmp_path, bad):
    root = make(tmp_path)
    with pytest.raises(ValueError):
        prompts.save_version("extract", "base", bad, root)


def test_base_and_addons_are_versioned_separately(tmp_path):
    root = make(tmp_path)
    prompts.save_version("extract", "base", "b1", root)
    assert prompts.versions("extract", "addons", root) == []
    prompts.save_version("extract", "addons", "a1", root)
    assert prompts.versions("extract", "base", root) == ["b1"]
    assert prompts.current("extract", "addons", root) == "a1"


def test_unknown_version_is_refused(tmp_path):
    root = make(tmp_path)
    with pytest.raises(FileNotFoundError):
        prompts.use_version("extract", "base", "nope", root)
