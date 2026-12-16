import json

from play import runs
from play.settings import Settings
from play.studio.server import run_info
from tests.fakes import fake, photo
from tests.test_runs import sample


def test_run_info_for_text(tmp_path):
    folder = runs.run_sample(sample(tmp_path), Settings(), tmp_path / "runs", ask=fake())
    info = run_info(folder)
    assert list(info["steps"]) == ["read", "extract"]
    assert info["steps"]["read"]["text"] == "Maya lent Sam a bike.\n"
    graph = info["steps"]["extract"]["graph"]
    assert graph["compact"]["edges"][0]["s"] == "n1" and graph["full"]["edges"][0]["source"] == "n1"


def test_run_info_for_a_photo(tmp_path):
    folder = runs.run_sample(
        photo(tmp_path / "receipt.png"), Settings(), tmp_path / "runs", ask=fake()
    )
    info = run_info(folder)
    assert list(info["steps"]) == ["read", "compress", "transcribe", "extract"]
    assert info["steps"]["read"]["original"] == "1-read/original.png"
    assert info["steps"]["compress"]["pages"] == ["page-1.jpg"]
    assert info["steps"]["compress"]["sizes"][0]["after"]["width"] == 1600
    assert info["steps"]["transcribe"]["text"].startswith("CORNER CYCLES")


def test_run_info_after_a_failed_call(tmp_path):
    folder = runs.run_sample(
        sample(tmp_path), Settings(), tmp_path / "runs", ask=fake(error="no key")
    )
    info = run_info(folder)
    assert info["steps"]["extract"]["graph"] is None
    assert info["steps"]["extract"]["call"]["error"] == "no key"


def test_a_run_saved_before_steps_existed_still_shows(tmp_path):
    folder = tmp_path / "runs" / "2026-01-01-0000-old"
    folder.mkdir(parents=True)
    old = {
        "run": "2026-01-01-0000-old",
        "sample": "old.txt",
        "started": "2026-01-01T00:00:00",
        "settings": Settings().model_dump(),
        "nodes": 1,
        "edges": 0,
    }
    (folder / "summary.json").write_text(json.dumps(old))
    info = run_info(folder)
    assert info["summary"]["steps"] == [] and info["summary"]["pages"] == 0
