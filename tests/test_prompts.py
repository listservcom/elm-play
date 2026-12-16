import pytest

from play import prompts


def make(tmp_path):
    (tmp_path / "extract" / "base").mkdir(parents=True)
    (tmp_path / "extract" / "addons").mkdir()
    (tmp_path / "extract" / "base" / "plain.md").write_text("Graph it.\n")
    (tmp_path / "extract" / "addons" / "short.md").write_text("Be short.\n")
    return tmp_path


def test_base_then_addons(tmp_path):
    root = make(tmp_path)
    assert prompts.compose("extract", "plain", ["short"], root) == "Graph it.\n\nBe short.\n"


def test_save_as_base_never_overwrites(tmp_path):
    root = make(tmp_path)
    prompts.save_base("extract", "plain-short", "x", root)
    assert prompts.names("extract", "base", root) == ["plain", "plain-short"]
    with pytest.raises(FileExistsError):
        prompts.save_base("extract", "plain", "x", root)


def test_a_missing_addon_names_what_there_is(tmp_path):
    root = make(tmp_path)
    with pytest.raises(FileNotFoundError, match="there is: short"):
        prompts.compose("extract", "plain", ["nope"], root)
