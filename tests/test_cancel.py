import json

from play import runs
from play.settings import Settings
from tests.fakes import fake


def test_cancel_is_refused_when_no_run_is_going():
    assert runs.request_cancel("2026-01-01-0000-nothing") is False


def test_a_run_asked_to_stop_stops_before_its_next_step(tmp_path):
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    asked = []

    def on_folder(folder):
        # the stop comes in while the run is starting: its first step must not begin
        asked.append(runs.request_cancel(folder.name))

    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake(), on_folder=on_folder)
    assert asked == [True]
    summary = json.loads((folder / "summary.json").read_text())
    assert summary["running"] is False
    assert summary["steps"] == []
    assert "stopped by you" in summary["error"]
    assert folder.name not in runs._ACTIVE and folder.name not in runs._CANCEL


def test_a_run_not_asked_to_stop_runs_normally(tmp_path):
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake())
    summary = json.loads((folder / "summary.json").read_text())
    assert "stopped by you" not in (summary.get("error") or "")
    assert summary["steps"]
