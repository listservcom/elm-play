import json
import threading
import time

import pytest

from play import batch, runs
from play.settings import Settings
from tests.fakes import fake, photo


@pytest.fixture
def roots(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path / "runs")
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples" / "a.txt").write_text("Maya met Raj.")
    (tmp_path / "samples" / "b.txt").write_text("Raj met Lee.")
    photo(tmp_path / "samples" / "p.jpg")
    return tmp_path


def find_sample(root):
    def find(name):
        path = root / "samples" / name
        if not path.is_file():  # like the studio's own lookup
            raise ValueError(f"no sample called {name!r}")
        return path

    return find


def wait(root, batch_id):
    for _ in range(400):
        data = batch.read_batch(batch_id, root / "batches")
        if not data["running"]:
            return batch.info(batch_id, root / "batches")
        time.sleep(0.05)
    raise AssertionError("the batch did not finish")


def begin(root, files, repeats=3, repeat_from="extract", ask=None):
    return batch.start(
        "trial",
        files,
        Settings(),
        repeats,
        repeat_from,
        2,
        find_sample(root),
        ask or fake(),
        root / "batches",
    )


def test_repeats_start_from_extract_and_reuse_the_first_run(roots):
    got = wait(roots, begin(roots, ["a.txt", "b.txt"]))
    for file in ("a.txt", "b.txt"):
        entry = got["files"][file]
        assert len(entry["runs"]) == 3 and entry["planned"] == 3
        assert all(not r["running"] and not r["error"] for r in entry["runs"])
    reused = [
        runs.Summary.model_validate_json((runs.find(r["run"]) / "summary.json").read_text()).reused
        for r in got["files"]["a.txt"]["runs"]
    ]
    assert sorted(len(x) for x in reused) == [
        0,
        1,
        1,
    ]  # the first run reuses nothing; a text file has read to reuse


def test_repeat_from_read_runs_everything_again(roots):
    got = wait(roots, begin(roots, ["p.jpg"], repeats=2, repeat_from="read"))
    summaries = [
        runs.Summary.model_validate_json((runs.find(r["run"]) / "summary.json").read_text())
        for r in got["files"]["p.jpg"]["runs"]
    ]
    assert [s.reused for s in summaries] == [[], []]


def test_repeats_are_skipped_when_the_first_run_left_nothing_to_reuse(roots):
    # a photo whose transcribe tool fails has no text, so extract can't start from it
    got = wait(roots, begin(roots, ["p.jpg"], repeats=4, ask=fake(error="boom", transcript="")))
    entry = got["files"]["p.jpg"]
    assert len(entry["runs"]) == 1 and entry["skipped"] == 3 and entry["planned"] == 1


def test_parallel_runs_get_their_own_folders(roots):
    got = wait(roots, begin(roots, ["a.txt"], repeats=6, repeat_from="read"))
    names = [r["run"] for r in got["files"]["a.txt"]["runs"]]
    assert len(set(names)) == 6


def test_no_files_or_missing_files_are_refused(roots):
    with pytest.raises(ValueError):
        begin(roots, [])
    with pytest.raises(ValueError):
        begin(roots, ["nope.txt"])
    with pytest.raises(ValueError):
        begin(roots, ["a.txt"], repeat_from="transcribe")


def test_info_and_stable_report_what_held_still(roots):
    bid = begin(roots, ["a.txt"], repeats=3)
    got = wait(roots, bid)
    entry = got["files"]["a.txt"]
    # the pretend model says the same thing every time, but its second node has no label to match on,
    # so that node is a one-off in each run: Maya and the edge are stable, the other three items are not
    assert entry["stable"] == 40 and entry["oneoffs"] == 3
    union = batch.stable(bid, "a.txt", roots / "batches")
    assert union["runs"] == 3 and union["full"]["nodes"][0]["seen"] == "3/3"
    with pytest.raises(FileNotFoundError):
        batch.stable(bid, "b.txt", roots / "batches")


def read_log(bid, root):
    """A batch's events, newest first, as the log file holds them."""
    lines = batch.log_path(bid, root / "batches").read_text().splitlines()
    return [json.loads(line) for line in reversed(lines)]


def test_the_log_says_what_each_run_did(roots):
    bid = begin(roots, ["p.jpg"], repeats=2)
    wait(roots, bid)
    events = read_log(bid, roots)
    msgs = [(e["level"], e["tool"], e["msg"].split(" ·")[0]) for e in events]
    assert ("info", None, "batch done") in msgs
    steps = {(e["n"], e["tool"]) for e in events if e["tool"] and e["level"] == "info"}
    assert (1, "transcribe") in steps and (1, "extract") in steps
    assert (2, "extract") in steps and (2, "transcribe") not in steps  # the repeat reused the text
    assert any(
        e["level"] == "warn" and "n3" in e["msg"] for e in events
    )  # the pretend graph has a dangling edge
    assert [e["t"] for e in events] == sorted((e["t"] for e in events), reverse=True)
    assert events[0]["msg"] == "batch done" and events[-1]["msg"].startswith("batch started")


def test_a_failed_call_is_an_error_event(roots):
    bid = begin(roots, ["p.jpg"], repeats=1, ask=fake(error="boom\nmore", transcript=""))
    wait(roots, bid)
    errors = [e for e in read_log(bid, roots) if e["level"] == "error"]
    assert errors and errors[0]["tool"] == "transcribe" and errors[0]["msg"] == "boom"


def test_batch_runs_carry_the_batch_id(roots):
    bid = begin(roots, ["a.txt"], repeats=2)
    got = wait(roots, bid)
    for r in got["files"]["a.txt"]["runs"]:
        s = runs.Summary.model_validate_json((runs.find(r["run"]) / "summary.json").read_text())
        assert s.batch == bid


def test_model_calls_share_the_batch_limit(roots):
    # the limit counts model calls across the whole batch, not samples: never more than two in flight
    lock = threading.Lock()
    flying = {"now": 0, "most": 0}
    answer = fake()

    def counted(*args, **kwargs):
        with lock:
            flying["now"] += 1
            flying["most"] = max(flying["most"], flying["now"])
        time.sleep(0.05)
        try:
            return answer(*args, **kwargs)
        finally:
            with lock:
                flying["now"] -= 1

    wait(roots, begin(roots, ["a.txt", "b.txt"], repeats=3, repeat_from="extract", ask=counted))
    assert 1 <= flying["most"] <= 2


def test_a_stopped_batch_makes_no_more_model_calls(roots):
    # stop while calls are queued for a slot: the queued runs give up instead of calling the model
    calls = []
    answer = fake()
    release = threading.Event()

    def held(*args, **kwargs):
        calls.append(1)
        release.wait(5)  # the first call holds the only slot until we let it go
        return answer(*args, **kwargs)

    folder = batch.start(
        "plain-0.0", ["a.txt", "b.txt"], Settings(), 4, "read", 1, find_sample(roots),
        ask_fn=held, root=roots / "batches",
    )
    for _ in range(200):
        if calls:
            break
        time.sleep(0.02)
    assert batch.stop(folder, roots / "batches")
    release.set()
    data = wait(roots, folder)
    assert data["stopped"] is True
    assert len(calls) == 1  # only the call already holding the slot went ahead


def test_a_batch_left_running_by_a_stopped_studio_is_closed(roots):
    folder = roots / "batches" / "2026-01-01-000000-plain-0.0"
    folder.mkdir(parents=True)
    (folder / "batch.json").write_text('{"id": "x", "running": true, "files": {}}')
    closed = batch.close_stale(roots / "batches")
    assert closed == [folder.name]
    data = batch.read_batch(folder.name, roots / "batches")
    assert data["running"] is False and data["stopped"] is True
    assert batch.close_stale(roots / "batches") == []  # nothing left to close
