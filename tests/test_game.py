import json
import time

import pytest

from play import batch, prompts, runs
from play.game import judge, parts, report, round, score
from tests.fakes import fake


@pytest.fixture
def roots(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(batch, "BATCHES", tmp_path / "batches")
    samples = tmp_path / "samples"
    samples.mkdir()
    (samples / "a.txt").write_text("Maya lent Sam a bike.")
    (samples / "b.txt").write_text("Sam paid Maya 5.")
    games = tmp_path / "games"

    def put(path, data):
        (games / path).parent.mkdir(parents=True, exist_ok=True)
        (games / path).write_text(json.dumps(data))

    put("trial.json", {"goal": "who lent what", "services": ["holdings"],
                       "samples": ["a.txt", "b.txt"], "players": ["plain-0.0"], "repeats": 2})
    put("services/holdings.json", {"about": "what they hold", "needs": [
        {"id": "holds", "ask": "what do they hold?"}, {"id": "ids", "ask": "what is it?", "level": "type"}]})
    put("players/plain-0.0.json", {"note": "the baseline"})
    put("answers/a.txt.json", {"holdings": {"holds": "Sam holds a bike", "ids": ""}})
    return tmp_path


def find_sample(root):
    def find(name):
        path = root / "samples" / name
        if not path.is_file():
            raise ValueError(f"no sample called {name!r}")
        return path

    return find


def play(roots):
    rid = round.start("trial", find_sample(roots), fake(), roots / "rounds", roots / "games")
    for batch_id in round.read(rid, roots / "rounds")["batches"].values():
        for _ in range(400):
            if not batch.read_batch(batch_id)["running"]:
                break
            time.sleep(0.05)
    return rid


def test_only_needs_with_an_answer_count(roots):
    g = parts.game("trial", roots / "games")
    assert [n.id for _, n, _ in parts.needs_for(g, "a.txt", roots / "games")] == ["holds"]
    assert parts.needs_for(g, "b.txt", roots / "games") == []


def test_a_round_plays_every_sample_for_every_player(roots):
    rid = play(roots)
    turns = round.turns(rid, roots / "rounds")
    assert len(turns) == 4  # 2 samples × 2 tries
    assert {t["player"] for t in turns} == {"plain-0.0"}
    assert all(not t["running"] for t in turns)
    # the player is kept as it played
    assert round.read(rid, roots / "rounds")["players"]["plain-0.0"]["note"] == "the baseline"


def test_a_missing_sample_is_refused_before_anything_starts(roots):
    (roots / "samples" / "b.txt").unlink()
    with pytest.raises(ValueError):
        round.start("trial", find_sample(roots), fake(), roots / "rounds", roots / "games")
    assert not (roots / "rounds").exists()


def test_verdicts_add_up_in_the_tally_and_the_report(roots):
    rid = play(roots)
    first = next(t for t in round.turns(rid, roots / "rounds") if t["sample"] == "a.txt")
    round.save_verdict(rid, "plain-0.0", first["run"], {"holdings/holds": "half"}, "close", root=roots / "rounds")
    t = score.tally(rid, "you", roots / "rounds", roots / "games")["plain-0.0"]
    assert (t["points"], t["half"], t["judged"], t["turns"]) == (5, 1, 1, 4)
    text = report.write(rid, roots / "rounds", roots / "games")
    assert "Verdict (you): holdings/holds half" in text and "Note: close" in text
    assert (roots / "rounds" / rid / "report.md").exists()


def test_a_bad_mark_is_refused(roots):
    rid = play(roots)
    with pytest.raises(ValueError):
        round.save_verdict(rid, "plain-0.0", "x", {"holdings/holds": "great"}, root=roots / "rounds")


def test_sentences_read_any_graph():
    from play.graph import read_graph

    g = read_graph('{"nodes": [{"id": "n1", "l": "Maya"}, {"id": "n2", "l": "bike"}, {"id": "n3", "l": "alone"}],'
                   ' "edges": [{"id": "e1", "s": "n1", "t": "n2", "l": "lent"}]}')
    assert report.sentences(g) == [
        {"subject": "Maya", "lines": [("lent", "bike")]},
        {"subject": "alone", "lines": []},
    ]


def test_a_player_with_a_missing_prompt_runs_the_oldest_base_and_the_round_says_so(roots):
    (roots / "games" / "players" / "plain-0.0.json").write_text(json.dumps({"settings": {"extract": {"base": "gone"}}}))
    rid = round.start("trial", find_sample(roots), fake(), roots / "rounds", roots / "games")
    recorded = json.loads((roots / "rounds" / rid / "round.json").read_text())
    base = recorded["players"]["plain-0.0"]["settings"]["extract"]["base"]
    assert base == prompts.default_base("extract") and base != "gone"


def test_a_finished_round_is_not_running(roots):
    rid = play(roots)
    assert round.running(rid, roots / "rounds") is False


def test_a_stopped_round_starts_no_more_turns(roots):
    import threading

    gate = threading.Event()
    inner = fake()

    def held(*a, **k):  # every model call waits until the round has been stopped
        gate.wait(5)
        return inner(*a, **k)

    rid = round.start("trial", find_sample(roots), held, roots / "rounds", roots / "games")
    time.sleep(0.2)
    assert round.stop(rid, roots / "rounds") is True
    gate.set()
    for batch_id in round.read(rid, roots / "rounds")["batches"].values():
        for _ in range(400):
            if not batch.read_batch(batch_id)["running"]:
                break
            time.sleep(0.05)
    assert round.running(rid, roots / "rounds") is False
    turns = round.turns(rid, roots / "rounds")
    assert len(turns) < 4  # the repeats never started
    assert round.planned(rid, roots / "rounds") == len(turns)
    assert round.stop(rid, roots / "rounds") is False  # nothing left to stop


def test_a_new_player_or_judge_cannot_take_a_name_or_settings_already_in_use(roots):
    games = roots / "games"
    parts.save_player(parts.Player(name="a-0.0", told="record"), False, games, create=True)
    with pytest.raises(ValueError, match="already a player called a-0.0"):
        parts.save_player(parts.Player(name="a-0.0", note="x"), False, games, create=True)
    # the same settings under another name is the same player: refused, and the first one stays
    with pytest.raises(ValueError, match="a-0.0 already has these settings"):
        parts.save_player(parts.Player(name="b-0.0", told="record"), False, games, create=True)
    assert "b-0.0" not in parts.player_names(games) and "a-0.0" in parts.player_names(games)
    (games / "judges").mkdir(exist_ok=True)
    (games / "judges" / "j-0.0.json").write_text('{"model": "gpt-6-luna"}')
    (games / "judges" / "j-0.0.md").write_text("Judge it.")
    with pytest.raises(ValueError, match="already has these settings"):
        parts.save_judge(parts.Judge(name="k-0.0", model="gpt-6-luna", prompt="Judge it."), False, games, create=True)
    with pytest.raises(ValueError, match="already a judge called j-0.0"):
        parts.save_judge(parts.judge("j-0.0", games), False, games, create=True)
    parts.save_judge(parts.Judge(name="k-0.0", model="gpt-6-luna", prompt="Keep it."), False, games, create=True)
    assert parts.judge_names(games) == ["j-0.0", "k-0.0"]


def test_a_player_that_has_played_cannot_change_but_gets_a_next_version(roots):
    play(roots)
    games = roots / "games"
    assert "plain-0.0" in round.played(roots / "rounds")
    p = parts.player("plain-0.0", games)
    with pytest.raises(ValueError, match="make a new version"):
        parts.save_player(p, played=True, root=games)
    name = parts.next_version("plain-0.0", games)
    assert name == "plain-0.1"
    parts.copy_player(p.model_copy(update={"name": name, "note": "next"}), root=games)
    assert parts.player("plain-0.1", games).note == "next"
    assert parts.next_version("plain-0.0", games) == "plain-0.2"


def test_a_service_with_a_bad_level_or_twin_needs_is_refused(roots):
    with pytest.raises(ValueError, match="level"):
        parts.save_service(parts.Service(name="x", needs=[parts.Need(id="a", ask="?", level="huge")]), roots / "games")
    with pytest.raises(ValueError, match="same id"):
        parts.save_service(parts.Service(name="x", needs=[parts.Need(id="a", ask="?"), parts.Need(id="a", ask="!")]), roots / "games")
    with pytest.raises(ValueError):
        parts.save_game(parts.Game(name="../escape"), roots / "games")


def test_clearing_a_round_takes_its_runs_batches_and_verdicts(roots):
    rid = play(roots)
    names = [t["run"] for t in round.turns(rid, roots / "rounds")]
    round.save_verdict(rid, "plain-0.0", names[0], {"holdings/holds": "met"}, root=roots / "rounds")
    batch_ids = list(round.read(rid, roots / "rounds")["batches"].values())
    assert round.clear(rid, roots / "rounds") == 4
    assert not (roots / "rounds" / rid).exists()
    assert not any((roots / "runs").glob("*"))
    assert all(not (roots / "batches" / b).exists() for b in batch_ids)
    with pytest.raises(FileNotFoundError):
        round.read(rid, roots / "rounds")



def wait_judge(rid, name):
    for _ in range(400):
        if not judge.status(rid, name).get("running"):
            return judge.status(rid, name)
        time.sleep(0.05)
    raise AssertionError("the judge did not finish")


def test_a_model_judge_saves_its_own_verdicts_beside_yours(roots):
    games = roots / "games"
    (games / "judges").mkdir()
    (games / "judges" / "j-0.0.json").write_text('{"model": "gpt-6-luna"}')
    (games / "judges" / "j-0.0.md").write_text("Judge it.")
    rid = play(roots)
    first = next(t for t in round.turns(rid, roots / "rounds") if t["sample"] == "a.txt")
    round.save_verdict(rid, "plain-0.0", first["run"], {"holdings/holds": "missed"}, root=roots / "rounds")
    answer = '{"needs": {"holdings/holds": "met", "made/up": "met"}, "used": ["n1", "e1"], "note": "fine"}'
    judge.start(rid, "j-0.0", fake(answer=answer), roots / "rounds", games)
    got = wait_judge(rid, "j-0.0")
    assert got["done"] == 2 and not got["errors"]  # only a.txt has needs with answers
    mine = round.verdicts(rid, "j-0.0", roots / "rounds")
    v = mine[("plain-0.0", first["run"])]
    assert v["needs"] == {"holdings/holds": "met"} and v["used"] == ["n1", "e1"] and v["note"] == "fine"
    # yours is untouched, and both judges are listed, you first
    assert round.verdicts(rid, "you", roots / "rounds")[("plain-0.0", first["run"])]["needs"]["holdings/holds"] == "missed"
    assert round.judges(rid, roots / "rounds") == ["you", "j-0.0"]
    # judging again fills in only what is missing: nothing
    judge.start(rid, "j-0.0", fake(answer=answer), roots / "rounds", games)
    assert wait_judge(rid, "j-0.0")["total"] == 0


def test_stats_come_from_one_judges_verdicts(roots):
    games = roots / "games"
    rid = play(roots)
    a = [t for t in round.turns(rid, roots / "rounds") if t["sample"] == "a.txt"]
    round.save_verdict(rid, "plain-0.0", a[0]["run"], {"holdings/holds": "met"}, root=roots / "rounds", used=["n1"])
    round.save_verdict(rid, "plain-0.0", a[1]["run"], {"holdings/holds": "half"}, root=roots / "rounds")
    s = score.stats(rid, "you", roots / "rounds", games)["plain-0.0"]
    assert s["insight"] == 75.0  # 15 of 20 points
    assert s["steadiness"] == 0.0  # the two tries were marked differently
    assert s["range"] == 100.0  # a.txt is the only sample with needs, and it is at least half
    assert s["thrift"] == 100.0  # the only player is the cheapest
    assert s["focus"] is not None and 0 < s["focus"] <= 100
    assert s["score"] is not None and s["leash"] and s["leash"] > 0
    board = score.leaderboard("trial", "you", roots / "rounds", games)
    assert board == [{"player": "plain-0.0", "rounds": 1, "latest": s["score"], "best": s["score"]}]


def test_a_judges_answer_is_read_safely():
    marks, used, note, _ = judge.read_answer('{"needs": {"a/x": "great", "a/y": "half"}}', ["a/x", "a/y", "a/z"])
    assert marks == {"a/x": "missed", "a/y": "half", "a/z": "missed"} and used == [] and note == ""


def test_a_judge_sends_its_temperature_and_the_verdict_records_what_went(roots):
    games = roots / "games"
    (games / "judges").mkdir()
    (games / "judges" / "j-0.0.json").write_text('{"model": "gpt-6-luna", "reasoning": "none", "temperature": 0.3}')
    (games / "judges" / "j-0.0.md").write_text("Judge it.")
    rid = play(roots)
    seen = []
    answer = fake(answer='{"needs": {"holdings/holds": "met"}}')

    def watched(*args, **kwargs):
        seen.append(kwargs.get("temperature"))
        return answer(*args, **kwargs)

    judge.start(rid, "j-0.0", watched, roots / "rounds", games)
    wait_judge(rid, "j-0.0")
    assert seen and set(seen) == {0.3}
    v = next(iter(round.verdicts(rid, "j-0.0", roots / "rounds").values()))
    assert v["call"]["model"] == "gpt-6-luna" and v["call"]["asked_temperature"] == 0.3
    assert {"input_tokens", "output_tokens", "seconds", "temperature"} <= set(v["call"])


def test_a_judge_can_be_deleted_unless_it_has_judged(roots):
    games = roots / "games"
    (games / "judges").mkdir()
    (games / "judges" / "j-0.0.json").write_text('{"model": "gpt-6-luna"}')
    (games / "judges" / "j-0.0.md").write_text("Judge it.")
    (games / "judges" / "k-0.0.json").write_text('{"model": "gpt-6-luna"}')
    (games / "judges" / "k-0.0.md").write_text("Keep it.")
    parts.save_game(parts.Game(name="g", goal="g", services=[], samples=[], players=[], judge="j-0.0"), games)
    with pytest.raises(ValueError, match="stays"):
        parts.delete_judge("k-0.0", True, games)
    parts.delete_judge("j-0.0", False, games)
    assert parts.judge_names(games) == ["k-0.0"]
    assert not (games / "judges" / "j-0.0.md").exists()
    assert parts.game(next(iter(parts.game_names(games))), games).judge == ""


def test_a_judge_that_has_judged_is_versioned_not_changed(roots):
    games = roots / "games"
    (games / "judges").mkdir()
    (games / "judges" / "j-0.0.json").write_text('{"model": "gpt-6-luna"}')
    (games / "judges" / "j-0.0.md").write_text("Judge it.")
    j = parts.judge("j-0.0", games)
    parts.save_judge(j.model_copy(update={"reasoning": "none"}), False, games)
    assert parts.judge("j-0.0", games).reasoning == "none" and parts.judge("j-0.0", games).prompt == "Judge it."
    with pytest.raises(ValueError, match="new version"):
        parts.save_judge(j, True, games)
    new = parts.next_judge("j-0.0", games)
    assert new == "j-0.1" and parts.judge(new, games).prompt == "Judge it."
