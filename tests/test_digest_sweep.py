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


def test_run_digest_has_settings_and_the_graph(work):
    bid = run_batch(work, repeats=1)
    name = batch.info(bid)["files"]["a.txt"]["runs"][0]["run"]
    text = digest.run_digest(name)
    assert "steps: read, extract" in text and "graph (compact):" in text and '"l": "Maya"' in text


def test_sweep_clears_work_and_keeps_samples_and_running_runs(work):
    bid = run_batch(work)
    (work / "archive" / "old").mkdir(parents=True)
    (work / "archive" / "old" / "summary.json").write_text('{"running": false}')
    live = work / "runs" / "still-going"
    live.mkdir()
    (live / "summary.json").write_text('{"running": true}')
    got = sweep.sweep()
    assert got["runs"] == 4 and got["archived"] == 1 and got["batches"] == 1 and got["logs"] == 1
    assert [p.name for p in (work / "runs").iterdir()] == ["still-going"]
    assert (work / "samples" / "a.txt").exists()
    assert not (work / "batches" / bid).exists()


def test_the_run_digest_names_the_temperature_only_when_it_was_sent(work):
    low = run_batch(work, repeats=1)
    name = batch.info(low)["files"]["a.txt"]["runs"][0]["run"]
    assert "temp" not in digest.run_digest(name).splitlines()[0]  # reasoning low: not sent
    s = Settings()
    s.extract.reasoning = "none"
    bid = batch.start("t", ["a.txt"], s, 1, "extract", 1, lambda n: work / "samples" / n, fake())
    finish(bid)
    name = batch.info(bid)["files"]["a.txt"]["runs"][0]["run"]
    assert "gpt-6-luna · none · temp 0" in digest.run_digest(name).splitlines()[0]


def test_the_sweep_takes_finished_rounds_too(work, monkeypatch):
    from play.game import round

    monkeypatch.setattr(round, "ROUNDS", work / "rounds")
    bid = run_batch(work, repeats=1)
    (work / "rounds" / "r1").mkdir(parents=True)
    (work / "rounds" / "r1" / "round.json").write_text(json.dumps({"id": "r1", "batches": {"p": bid}}))
    assert sweep.sweep()["rounds"] == 1
    assert not (work / "rounds" / "r1").exists()
