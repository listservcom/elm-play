import pytest

from play import prompts


@pytest.fixture(autouse=True)
def own_prompts(tmp_path, monkeypatch):
    """Every test gets its own prompts folder with one base per tool, so none reads the repo's (or your) prompts."""
    root = tmp_path / "prompts-for-tests"
    monkeypatch.setattr(prompts, "PROMPTS", root)
    prompts.create("transcribe", "base", "plain", "Transcribe it.", root=root)
    prompts.create("extract", "base", "0.0", "Graph it.", root=root)
    return root
