import json

from play import runs
from play.settings import Settings
from tests.fakes import fake


def test_a_run_records_the_prompt_ids_it_used(tmp_path, own_prompts):
    # runs read the prompts folder, so this checks the base the settings name is recorded with its id
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake())
    used = json.loads((folder / "summary.json").read_text())["prompts_used"]["extract"]
    assert used["base"]["name"] == Settings().extract.base == "0.0"
    assert used["base"]["id"].startswith("v_")
    assert used["addon"] is None


def test_a_base_left_out_is_the_oldest_in_the_folder(tmp_path, monkeypatch):
    from play import prompts

    monkeypatch.setattr(prompts, "PROMPTS", tmp_path)
    assert prompts.default_base("extract", tmp_path) == ""
    prompts.create("extract", "base", "0.0", "Graph it.", root=tmp_path)
    prompts.create("extract", "base", "a-later-one", "Graph it again.", root=tmp_path)
    assert prompts.default_base("extract", tmp_path) == "0.0"
