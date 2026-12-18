import json
import time

import pytest

from play import batch, runs
from play.game import learned, parts, round, score
from tests.fakes import fake


@pytest.fixture
def roots(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(batch, "BATCHES", tmp_path / "batches")
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples" / "a.txt").write_text("Maya lent Sam a bike.")
    games = tmp_path / "games"

    def put(path, data):
        (games / path).parent.mkdir(parents=True, exist_ok=True)
        (games / path).write_text(json.dumps(data))

    put("trial.json", {"services": ["holdings"], "samples": ["a.txt"], "players": ["plain-0.0", "rich-0.0"], "repeats": 2})
    put("services/holdings.json", {"needs": [
        {"id": "holds", "ask": "what do they hold?", "level": "record"},
        {"id": "what", "ask": "what kind of thing?", "level": "kind"},
        {"id": "ids", "ask": "which one exactly?", "level": "type"}]})
    put("players/plain-0.0.json", {"note": "the baseline"})
    put("players/rich-0.0.json", {"note": "another"})
    put("answers/a.txt.json", {"holdings": {"holds": "Sam holds a bike", "what": "a loan", "ids": "the bike"}})
    return tmp_path


def play(roots):
    find = lambda name: roots / "samples" / name  # noqa: E731
    rid = round.start("trial", find, fake(), roots / "rounds", roots / "games")
    for batch_id in round.read(rid, roots / "rounds")["batches"].values():
        for _ in range(400):
            if not batch.read_batch(batch_id)["running"]:
                break
            time.sleep(0.05)
    return rid


def mark(roots, rid, player, n, needs):
    t = [t for t in round.turns(rid, roots / "rounds") if t["player"] == player][n]
    round.save_verdict(rid, player, t["run"], needs, root=roots / "rounds")


def test_levels_open_one_after_another():
    tree = score.levels({"record": [10, 10], "kind": [0, 10], "type": [10, 10]})
    assert tree["record"]["unlocked"] and not tree["kind"]["unlocked"]
    assert not tree["type"]["unlocked"] and not tree["type"]["counts"]  # kind is shut, so type can't count
    # a level with nothing to test passes straight through
    assert score.levels({"record": [5, 10], "type": [10, 10]})["type"]["unlocked"]


def test_insight_counts_a_level_only_once_the_one_before_is_unlocked(roots):
    rid = play(roots)
    for n in (0, 1):
        mark(roots, rid, "plain-0.0", n, {"holdings/holds": "missed", "holdings/what": "met", "holdings/ids": "met"})
        mark(roots, rid, "rich-0.0", n, {"holdings/holds": "met", "holdings/what": "met", "holdings/ids": "missed"})
    s = score.stats(rid, "you", roots / "rounds", roots / "games")
    assert s["plain-0.0"]["insight"] == 0  # record missed: kind and type facts don't count yet
    assert s["plain-0.0"]["levels"]["record"]["unlocked"] is False
    assert s["rich-0.0"]["insight"] == pytest.approx(66.7)
    assert [s["rich-0.0"]["levels"][lv]["unlocked"] for lv in ("record", "kind", "type")] == [True, True, False]


def test_noticed_findings_come_from_the_verdicts(roots):
    rid = play(roots)
    mark(roots, rid, "plain-0.0", 0, {"holdings/holds": "met"})
    mark(roots, rid, "plain-0.0", 1, {"holdings/holds": "missed"})
    mark(roots, rid, "rich-0.0", 0, {"holdings/holds": "met", "holdings/what": "met"})
    mark(roots, rid, "rich-0.0", 1, {"holdings/holds": "met", "holdings/what": "met"})
    got = {(f["kind"], f["need"], f["player"]) for f in learned.noticed("trial", "you", roots / "rounds", roots / "games")}
    assert ("flips", "holdings/holds", "plain-0.0") in got
    assert ("nobody", "holdings/ids", "") in got
    assert ("only", "holdings/what", "rich-0.0") in got
    assert not any(k == "flips" and p == "rich-0.0" for k, _, p in got)


def test_findings_are_kept_once_and_dropped(roots):
    games = roots / "games"
    assert learned.kept(games) == []
    learned.keep("dates  come out as attributes", games)
    learned.keep("dates come out as attributes", games)  # the same line twice is kept once
    learned.keep("names stay whole", games)
    assert learned.kept(games) == ["dates come out as attributes", "names stay whole"]
    assert (games / "learned.md").read_text().startswith("# Learned")
    assert learned.drop("names stay whole", games) == ["dates come out as attributes"]


def test_promoting_a_finding_makes_an_add_on_and_a_next_player(roots):
    games, prompts_root = roots / "games", roots / "prompts"
    got = learned.promote("dates come out as attributes", "Make each date an event with who took part.",
                          "dated-events", "plain-0.0", ["receipt.jpg"], games, prompts_root)
    assert got == {"addon": "dated-events", "player": "plain-0.1"}
    p = parts.player("plain-0.1", games)
    assert p.settings.extract.addon == "dated-events"
    assert "dates come out as attributes" in p.note
    # the next one builds on the add-on the player already has
    got = learned.promote("names stay whole", "Split a person's name into its parts.", "split-names",
                          "plain-0.1", ["receipt.jpg"], games, prompts_root)
    text = (prompts_root / "extract" / "addon" / "split-names.md").read_text()
    assert "Make each date an event" in text and "Split a person's name" in text
    with pytest.raises(ValueError, match="names a sample"):
        learned.promote("x", "Read the receipt total.", "totals", "plain-0.0", ["receipt.jpg"], games, prompts_root)


def test_a_judges_missing_notes_are_kept_for_the_needs_short_of_met(roots):
    from play.game import judge

    marks, _, _, missing = judge.read_answer(
        '{"needs": {"a/x": "met", "a/y": "half", "a/z": "missed"}, "missing": {"a/x": "ignored", "a/y": "the date", "a/z": ""}}',
        ["a/x", "a/y", "a/z"],
    )
    assert marks == {"a/x": "met", "a/y": "half", "a/z": "missed"}
    assert missing == {"a/y": "the date"}  # met needs have none; an empty note is left out


def test_the_grid_has_a_row_per_need_and_sample_with_every_try(roots):
    rid = play(roots)
    mark(roots, rid, "plain-0.0", 0, {"holdings/holds": "met"})
    mark(roots, rid, "plain-0.0", 1, {"holdings/holds": "missed"})
    mark(roots, rid, "rich-0.0", 0, {"holdings/holds": "met", "holdings/what": "met"})
    mark(roots, rid, "rich-0.0", 1, {"holdings/holds": "met", "holdings/what": "met"})
    rows = {r["need"]: r for r in learned.grid("trial", "you", roots / "rounds", roots / "games")}
    assert rows["holdings/holds"]["flips"] == ["plain-0.0"]
    assert rows["holdings/holds"]["players"]["plain-0.0"] == ["met", "missed"]
    assert rows["holdings/what"]["only"] == "rich-0.0"
    assert rows["holdings/ids"]["nobody"] is True
