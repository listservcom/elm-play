from play import runs
from play.settings import Settings
from tests.test_runs import fake, sample


def test_a_run_keeps_its_own_log(tmp_path):
    folder = runs.run_sample(sample(tmp_path), Settings(), tmp_path / "runs", ask=fake())
    events = runs.read_run_log(folder)
    messages = [e["msg"] for e in events]
    assert messages[0] == "run finished"  # newest first
    assert messages[-1] == "run started"
    assert "step started" in messages
    assert all(e["level"] in {"info", "warn", "error"} for e in events)
