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


def test_a_md_with_no_index_entry_is_read_with_a_stable_created_at(tmp_path, own_prompts):
    from play import prompts

    d = own_prompts / "extract" / "base"
    (d / "rel_0.0.md").write_text("Relations, please.\n")
    got = prompts.variants("extract", "base", own_prompts)
    names = [v["name"] for v in got]
    assert "rel_0.0" in names
    entry = next(v for v in got if v["name"] == "rel_0.0")
    assert entry["id"].startswith("v_") and entry["file"] == "rel_0.0.md" and entry["created_at"]
    assert prompts.read("extract", "base", entry["id"], own_prompts).strip() == "Relations, please."
    # touching the file later does not move its created_at, so the default base stays the same
    stamp = entry["created_at"]
    (d / "rel_0.0.md").write_text("Relations, again.\n")
    again = next(v for v in prompts.variants("extract", "base", own_prompts) if v["name"] == "rel_0.0")
    assert again["created_at"] == stamp and again["id"] == entry["id"]


def test_an_entry_whose_file_is_gone_is_dropped_not_an_error(own_prompts, caplog):
    import json

    from play import prompts

    d = own_prompts / "extract" / "base"
    idx = json.loads((d / "index.json").read_text())
    idx["v_gone00"] = {"name": "graph-this-document", "file": "graph-this-document.md", "notes": "",
                       "created_at": "2020-01-01T00:00:00Z", "updated_at": "2020-01-01T00:00:00Z"}
    (d / "index.json").write_text(json.dumps(idx))
    names = [v["name"] for v in prompts.variants("extract", "base", own_prompts)]
    assert "graph-this-document" not in names and "0.0" in names
    assert "v_gone00" not in json.loads((d / "index.json").read_text())
    assert "graph-this-document" in caplog.text
    assert prompts.default_base("extract", own_prompts) == "0.0"
