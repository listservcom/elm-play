import json
import time
from pathlib import Path

import pytest

from play import runs
from play.studio import server
from tests.fakes import fake


def wait_done(folder: Path) -> dict:
    for _ in range(200):
        summary = json.loads((folder / "summary.json").read_text())
        if not summary["running"]:
            return summary
        time.sleep(0.05)
    raise AssertionError("the run did not finish")


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(server, "SAMPLES", tmp_path / "samples")
    monkeypatch.setattr(server, "EXAMPLES", Path("examples"))
    monkeypatch.setattr(server, "ASK", fake())
    return tmp_path


def test_a_run_starts_from_the_page_and_finishes(studio):
    name = server.start_run({"sample": "bike.txt", "settings": {}})
    summary = wait_done(studio / "runs" / name)
    assert summary["steps"] == ["read", "extract"] and summary["nodes"] == 2


def test_a_photo_runs_every_step(studio):
    name = server.start_run(
        {"sample": "receipt.jpg", "settings": {"compress": {"longest_side": 800}}}
    )
    summary = wait_done(studio / "runs" / name)
    assert summary["steps"] == ["read", "compress", "transcribe", "extract"]


def test_settings_from_the_page_are_used(studio):
    name = server.start_run({"sample": "bike.txt", "settings": {"extract": {"reasoning": "high"}}})
    assert wait_done(studio / "runs" / name)["settings"]["extract"]["reasoning"] == "high"


def test_an_unknown_sample_is_refused(studio):
    with pytest.raises(ValueError, match="no sample called"):
        server.start_run({"sample": "../secrets.txt"})


def test_a_bad_setting_is_refused(studio):
    with pytest.raises(ValueError):
        server.start_run({"sample": "bike.txt", "settings": {"extract": {"reasoning": "extreme"}}})


def test_an_upload_gets_a_clean_name(studio):
    assert server.save_upload("My Receipt (1).PNG", b"x") == "My-Receipt-1.png"
    assert server.save_upload("My Receipt (1).PNG", b"y") == "My-Receipt-1-2.png"


def test_an_unreadable_upload_is_refused(studio):
    with pytest.raises(ValueError, match="can't read"):
        server.save_upload("notes.docx", b"x")


def test_keys_say_set_or_not_never_the_value(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-not-real")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    status = server.keys_status()
    assert status == {"anthropic": False, "openai": True}
    assert "sk-not-real" not in json.dumps(status)


def test_a_run_can_start_from_an_earlier_run(studio):
    first = server.start_run({"sample": "receipt.jpg", "settings": {}})
    wait_done(studio / "runs" / first)
    again = server.start_run({"from_run": first, "from_step": "extract", "settings": {}})
    summary = wait_done(studio / "runs" / again)
    assert summary["reused_from"] == first and summary["reused"] == [
        "read",
        "compress",
        "transcribe",
    ]


def test_sets_and_batches_over_the_server_functions(studio, monkeypatch):
    from play import batch

    monkeypatch.setattr(batch, "SETS", studio / "sets")
    monkeypatch.setattr(batch, "BATCHES", studio / "batches")
    batch.write_set("trial", ["bike.txt"])
    bid = server.start_batch({"set": "trial", "repeats": 2, "settings": {}})
    for _ in range(200):
        got = batch.info(bid)
        if not got["running"]:
            break
        time.sleep(0.05)
    assert not got["running"] and len(got["files"]["bike.txt"]["runs"]) == 2
    one = server.start_batch({"set": "trial", "files": ["bike.txt"], "repeats": 1})
    assert one != bid
