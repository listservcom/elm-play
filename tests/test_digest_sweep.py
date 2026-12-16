import itertools
import json
import time

import pytest

from play import batch, digest, runs, sweep
from play.settings import Settings
from tests.fakes import fake

VARIANTS = [
    {
        "nodes": [{"id": "n1", "label": "Maya"}, {"id": "n2", "label": "Acme"}],
        "edges": [{"id": "e1", "s": "n1", "t": "n2", "label": "founded"}],
    },
    {
        "nodes": [
            {"id": "n1", "label": "Acme"},
            {"id": "n2", "label": "maya"},
            {"id": "n3", "label": "Zed"},
        ],
        "edges": [{"id": "e1", "s": "n2", "t": "n1", "label": "Founded"}],
    },
]


@pytest.fixture
def work(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(runs, "ARCHIVE", tmp_path / "archive")
    monkeypatch.setattr(batch, "BATCHES", tmp_path / "batches")
    monkeypatch.setattr(batch, "SETS", tmp_path / "sets")
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples" / "a.txt").write_text("Maya founded Acme.")
    return tmp_path


def finish(bid):
    for _ in range(400):
        if not batch.read_batch(bid)["running"]:
            return
        time.sleep(0.05)
    raise AssertionError("the batch did not finish")


def run_batch(work, repeats=4, ask=None):
    cycle = itertools.cycle(VARIANTS)

    def varying(*args, **kw):
        return fake(answer=json.dumps(next(cycle)))(*args, **kw)

    bid = batch.start(
        "trial",
        ["a.txt"],
        Settings(),
        repeats,
        "extract",
        1,
        lambda n: work / "samples" / n,
        ask or varying,
    )
    finish(bid)
    return bid


def test_file_digest_has_the_numbers_and_no_bytes(work):
    bid = run_batch(work)
    text = digest.file_digest(bid, "a.txt")
    assert text.startswith("a.txt · gpt-6-luna · low · 4 runs (extract repeated)")
    assert "prompts: extract: graph-this-document" in text
    # Zed is in 2 of 4 runs, the other three items are in all 4
    assert "stable 75% · one-offs 0" in text
    assert "nodes 2–3 · edges 1" in text
    assert 'unstable: "Zed" 2/4' in text
    assert "combined graph" in text and '"seen": "4/4"' in text
    assert "original text:" in text  # the source goes with the results
    assert "base64" not in text and len(text) < 3000


def test_the_set_digest_is_shorter_and_has_no_graph(work):
    bid = run_batch(work)
    batch.write_set("trial", ["a.txt", "b.txt"])
    text = digest.set_digest("trial", ["a.txt", "b.txt"])
    assert text.startswith("set: trial · 2 files") and "b.txt · not run yet" in text
    assert "combined graph" not in text and bid


def test_run_digest_has_settings_and_the_graph(work):
    bid = run_batch(work, repeats=1)
    name = batch.info(bid)["files"]["a.txt"]["runs"][0]["run"]
    text = digest.run_digest(name)
    assert "steps: read, extract" in text and "graph (compact):" in text and '"l": "Maya"' in text


def test_sweep_clears_work_and_keeps_samples_sets_and_running_runs(work):
    bid = run_batch(work)
    batch.write_set("trial", ["a.txt"])
    (work / "archive" / "old").mkdir(parents=True)
    (work / "archive" / "old" / "summary.json").write_text('{"running": false}')
    live = work / "runs" / "still-going"
    live.mkdir()
    (live / "summary.json").write_text('{"running": true}')
    got = sweep.sweep()
    assert got["runs"] == 4 and got["archived"] == 1 and got["batches"] == 1 and got["logs"] == 1
    assert [p.name for p in (work / "runs").iterdir()] == ["still-going"]
    assert (work / "samples" / "a.txt").exists() and batch.read_set("trial") == ["a.txt"]
    assert not (work / "batches" / bid).exists()


def test_digest_names_the_temperature_only_when_it_was_sent(work):
    low = run_batch(work, repeats=1)
    assert "temp" not in digest.file_digest(low, "a.txt").splitlines()[0]  # reasoning low: not sent
    cycle = itertools.cycle(VARIANTS)

    def varying(*args, **kw):
        return fake(answer=json.dumps(next(cycle)))(*args, **kw)

    s = Settings()
    s.extract.reasoning = "none"
    bid = batch.start("t", ["a.txt"], s, 1, "extract", 1, lambda n: work / "samples" / n, varying)
    finish(bid)
    assert (
        "gpt-6-luna · none · temp 0.0" in digest.file_digest(bid, "a.txt").splitlines()[0]
        or "temp 0" in digest.file_digest(bid, "a.txt").splitlines()[0]
    )
