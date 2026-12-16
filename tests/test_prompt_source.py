import json

import pytest

from play import prompts, runs
from play.settings import Settings
from tests.fakes import fake
from tests.test_prompts import make


def test_save_current_writes_the_selected_version(tmp_path):
    root = make(tmp_path)
    prompts.save_version("extract", "base", "v1", root)
    prompts.write("extract", "base", "plain", "Changed.\n", root)
    prompts.save_current("extract", "base", root)
    assert (root / "extract" / "versions" / "base" / "v1" / "plain.md").read_text() == "Changed.\n"
    assert prompts.current("extract", "base", root) == "v1"


def test_save_current_needs_a_selected_version(tmp_path):
    root = make(tmp_path)
    with pytest.raises(FileNotFoundError, match="save as a new version"):
        prompts.save_current("extract", "base", root)


def test_new_version_keeps_the_old_one_when_saved_from_live(tmp_path):
    root = make(tmp_path)
    prompts.save_version("extract", "base", "v1", root)
    prompts.write("extract", "base", "plain", "Second.\n", root)
    prompts.save_version("extract", "base", "v2", root)
    assert (root / "extract" / "versions" / "base" / "v1" / "plain.md").read_text() == "Graph it.\n"
    assert prompts.current("extract", "base", root) == "v2"


def test_ensure_versions_makes_v1_once(tmp_path):
    root = make(tmp_path)
    prompts.ensure_versions(root)
    prompts.ensure_versions(root)
    assert prompts.versions("extract", "base", root) == ["v1"]
    assert prompts.versions("extract", "addons", root) == ["v1"]


def test_a_run_records_the_versions_it_used(tmp_path, monkeypatch):
    chosen = {("extract", "base"): "v1"}
    monkeypatch.setattr(prompts, "current", lambda step, part, root=None: chosen.get((step, part)))
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake())
    summary = json.loads((folder / "summary.json").read_text())
    assert summary["prompt_versions"]["extract"] == {"base": "v1", "addons": None}
