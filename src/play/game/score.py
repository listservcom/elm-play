"""How a player did in a round, from one judge's verdicts. Pure arithmetic over files; nothing is stored,
so changing a weight or a judge just means counting again.

    points      a need met is 10, half met 5, missed 0
    insight     points as a share of what the judged turns could have earned, counted up the levels:
                kind points count only once record is unlocked, type points once kind is
    levels      per level (record, kind, type): its share of points, and whether it is unlocked
                (at least half, and the level before it unlocked too)
    focus       the share of a graph's nodes and edges a model judge said it used (less noise is better)
    steadiness  the share of needs marked the same on every try of a sample
    range       the share of samples where insight is at least half
    thrift      tokens and time, against the cheapest player in the round
    leash       how many words the extract prompt has: shown, not scored, for now

A stat with nothing to go on is None and leaves the score. The score is the stats' weighted average,
0 to 100, with the game's weights.
"""

import builtins
from pathlib import Path

from play import prompts, runs
from play.game import parts, round

POINTS = {"met": 10, "half": 5, "missed": 0}
STATS = ("insight", "focus", "steadiness", "range", "thrift")
LEVELS = parts.LEVELS  # record, then kind, then type: each opens the next


def _needs(g: parts.Game, sample: str, games: Path, cache: dict) -> dict[str, str]:
    """The needs that count for a sample, each with its level."""
    if sample not in cache:
        cache[sample] = {f"{s.name}/{n.id}": n.level for s, n, _ in parts.needs_for(g, sample, games)}
    return cache[sample]


def levels(by_level: dict[str, list[int]]) -> dict[str, dict]:
    """Each level's share of points, and whether it is unlocked: at least half, with the level before it unlocked.
    A level with no needs to test passes straight through. by_level maps a level to [points, possible]."""
    out, open_ = {}, True
    for lv in LEVELS:
        got, possible = by_level.get(lv, [0, 0])
        share = 100 * got / possible if possible else None
        unlocked = open_ and (share is None or share >= 50)
        out[lv] = {"share": round_(share), "unlocked": unlocked, "counts": open_}
        open_ = unlocked
    return out


def _game(data: dict, games: Path) -> parts.Game:
    try:
        return parts.game(data["game"], games)
    except FileNotFoundError:  # the game was deleted: score what the round kept
        return parts.Game(name=data["game"], samples=data["samples"])


def tally(round_id: str, judge: str = "you", rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> dict[str, dict]:
    """Per player: points, marks, turns judged, tokens and seconds, and points by service."""
    data = round.read(round_id, rounds)
    marks = round.verdicts(round_id, judge, rounds)
    out = {p: {"points": 0, "met": 0, "half": 0, "missed": 0, "judged": 0, "turns": 0,
               "input_tokens": 0, "output_tokens": 0, "seconds": 0.0, "services": {}}
           for p in data["players"]}
    for t in round.turns(round_id, rounds):
        row = out[t["player"]]
        row["turns"] += 1
        row["input_tokens"] += t.get("input_tokens") or 0
        row["output_tokens"] += t.get("output_tokens") or 0
        row["seconds"] += t.get("seconds") or 0.0
        v = marks.get((t["player"], t["run"]))
        if not v:
            continue
        row["judged"] += 1
        for key, mark in v["needs"].items():
            row[mark] += 1
            row["points"] += POINTS[mark]
            service = key.split("/")[0]
            row["services"][service] = row["services"].get(service, 0) + POINTS[mark]
    return out


def stats(round_id: str, judge: str = "you", rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> dict[str, dict]:
    """Per player: the tally, each stat (0 to 100, or None), leash, and the weighted score."""
    data = round.read(round_id, rounds)
    g = _game(data, games)
    marks = round.verdicts(round_id, judge, rounds)
    counts = tally(round_id, judge, rounds, games)
    cache: dict = {}
    per: dict[str, dict] = {p: {"possible": 0, "focus": [], "samples": {}, "levels": {}} for p in data["players"]}
    for t in round.turns(round_id, rounds):
        v = marks.get((t["player"], t["run"]))
        if not v:
            continue
        me = per[t["player"]]
        needs = _needs(g, t["sample"], games, cache)
        me["possible"] += 10 * len(needs)
        for k, lv in needs.items():
            tally_ = me["levels"].setdefault(lv, [0, 0])
            tally_[0] += POINTS[v["needs"].get(k, "missed")]
            tally_[1] += 10
        got = sum(POINTS[v["needs"].get(k, "missed")] for k in needs)
        me["samples"].setdefault(t["sample"], []).append((got, 10 * len(needs), {k: v["needs"].get(k, "missed") for k in needs}))
        if "used" in v:
            try:
                graph = runs.graph_of(runs.find(t["run"]))
            except FileNotFoundError:
                graph = None
            items = {x.id for x in graph.nodes} | {x.id for x in graph.edges} if graph else set()
            if items:
                me["focus"].append(100 * len(items & set(v["used"])) / len(items))

    # thrift: each player's tokens and seconds per turn, against the cheapest player's
    cost = {p: ((c["input_tokens"] + c["output_tokens"]) / c["turns"], c["seconds"] / c["turns"])
            for p, c in counts.items() if c["turns"]}

    def thrift(p: str):
        if p not in cost:
            return None
        parts_ = []
        for i in (0, 1):
            low = min(x[i] for x in cost.values())
            parts_.append(100 if cost[p][i] <= 0 else 100 * low / cost[p][i])
        return sum(parts_) / 2

    weights = g.weights or parts.WEIGHTS
    out = {}
    for p, me in per.items():
        samples = me["samples"]
        tree = levels(me["levels"])
        # insight climbs the tree: a level's points count only when the level before it is unlocked
        climbed = sum(me["levels"].get(lv, [0, 0])[0] for lv in LEVELS if tree[lv]["counts"])
        insight = 100 * climbed / me["possible"] if me["possible"] else None
        # steadiness: on a sample tried more than once, a need counts as steady when every try marked it the same
        steady, judged_needs = 0, 0
        for tries in samples.values():
            if len(tries) < 2:
                continue
            for k in tries[0][2]:
                judged_needs += 1
                steady += len({tr[2].get(k) for tr in tries}) == 1
        steadiness = 100 * steady / judged_needs if judged_needs else None
        scored = [s for s, tries in samples.items() if sum(x[1] for x in tries)]
        wide = sum(1 for s in scored if sum(x[0] for x in samples[s]) * 2 >= sum(x[1] for x in samples[s]))
        rng = 100 * wide / len(scored) if scored else None
        focus = sum(me["focus"]) / len(me["focus"]) if me["focus"] else None
        st = {"insight": insight, "focus": focus, "steadiness": steadiness, "range": rng, "thrift": thrift(p)}
        have = [(weights.get(k, 0), v) for k, v in st.items() if v is not None and weights.get(k, 0) > 0]
        score = sum(w * v for w, v in have) / sum(w for w, _ in have) if have and counts[p]["judged"] else None
        out[p] = counts[p] | {k: (round_(v)) for k, v in st.items()} | {"leash": leash(data["players"][p]), "score": round_(score), "levels": tree}
    return out


def round_(x):
    # builtins.round: this module's own name `round` is the game's round module
    return None if x is None else builtins.round(x, 1)


def leash(player: dict) -> int | None:
    """How many words the player's extract prompt has (its base and add-on), as it played."""
    x = player.get("settings", {}).get("extract", {})
    try:
        return len(prompts.compose("extract", x.get("base", ""), x.get("addon")).split())
    except FileNotFoundError:
        return None


def leaderboard(game_name: str, judge: str = "you", rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> list[dict]:
    """Each player of a game across its rounds, with one judge: rounds scored, the latest and the best score."""
    board: dict[str, dict] = {}
    for rid in reversed(round.round_ids(rounds)):  # oldest first, so the latest ends up last
        if round.read(rid, rounds).get("game") != game_name:
            continue
        for p, s in stats(rid, judge, rounds, games).items():
            if s["score"] is None:
                continue
            row = board.setdefault(p, {"player": p, "rounds": 0, "latest": None, "best": None})
            row["rounds"] += 1
            row["latest"] = s["score"]
            row["best"] = s["score"] if row["best"] is None else max(row["best"], s["score"])
    return sorted(board.values(), key=lambda r: -(r["best"] or 0))
