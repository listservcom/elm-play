import json

from play import runs
from play.settings import Settings
from tests.fakes import fake


def test_a_run_records_the_prompt_ids_it_used(tmp_path):
    # runs read the real prompts folder, so this checks the base the settings name is recorded with its id
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake())
    used = json.loads((folder / "summary.json").read_text())["prompts_used"]["extract"]
    assert used["base"]["name"] == Settings().extract.base
    assert used["base"]["id"].startswith("v_")
    assert used["addon"] is None
