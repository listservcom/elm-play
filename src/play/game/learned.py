"""What we learn from a game's rounds: findings noticed in the verdicts, the ones we keep, and promoting
a kept finding into a prompt.

    noticed   counted from one judge's verdicts across a game's rounds, no model:
                nobody   a need no player meets on any try
                flips    a need a player marks differently from try to try
                only     a need one player meets and the others miss
    kept      one line each in games/learned.md, with where we saw it
    promote   a prompt line for a kept finding: an extract add-on, and the next version of a player that uses it

Nothing noticed is stored: it is counted again each time. Only what you keep is written.
"""

import re
from pathlib import Path

from play import prompts
from play.game import parts, round

LEARNED = "learned.md"
HEADER = """# Learned

Findings we keep: things that repeat across rounds or kinds of sample. One line each, with where
we saw it.
"""


def _marks(game_name: str, judge: str, rounds: Path, games: Path) -> dict:
    """(need, sample, player) -> the marks of every judged try, with the rounds they came from."""
    g = parts.game(game_name, games)
    found: dict[tuple[str, str, str], dict] = {}
    for rid in round.round_ids(rounds):
        if round.read(rid, rounds).get("game") != game_name:
            continue
        verdicts = round.verdicts(rid, judge, rounds)
        needs: dict[str, list[str]] = {}
        for t in round.turns(rid, rounds):
            v = verdicts.get((t["player"], t["run"]))
            if not v:
                continue
            if t["sample"] not in needs:
                needs[t["sample"]] = [f"{s.name}/{n.id}" for s, n, _ in parts.needs_for(g, t["sample"], games)]
            for k in needs[t["sample"]]:
                row = found.setdefault((k, t["sample"], t["player"]), {"marks": [], "rounds": set()})
                row["marks"].append(v["needs"].get(k, "missed"))
                row["rounds"].add(rid)
    return found


def _asks(game_name: str, games: Path) -> dict[str, tuple[str, str]]:
    """need key -> its plain question and level."""
    out = {}
    for name in parts.game(game_name, games).services:
        try:
            for n in parts.service(name, games).needs:
                out[f"{name}/{n.id}"] = (n.ask, n.level)
        except FileNotFoundError:
            continue
    return out


def noticed(game_name: str, judge: str = "you", rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> list[dict]:
    """Findings counted from one judge's verdicts across a game's rounds. Each names its need, the samples
    and players it was seen on, and how many tries it rests on. The ones on most samples come first."""
    marks = _marks(game_name, judge, rounds, games)
    asks = _asks(game_name, games)
    groups: dict[tuple[str, str, str], dict] = {}

    def add(kind: str, need: str, who: str, sample: str, tries: int, rids: set) -> None:
        row = groups.setdefault((kind, need, who), {"samples": set(), "tries": 0, "rounds": set()})
        row["samples"].add(sample)
        row["tries"] += tries
        row["rounds"] |= rids

    by_need: dict[tuple[str, str], dict[str, dict]] = {}
    for (need, sample, player), row in marks.items():
        by_need.setdefault((need, sample), {})[player] = row
        if len(set(row["marks"])) > 1:
            add("flips", need, player, sample, len(row["marks"]), row["rounds"])
    for (need, sample), players in by_need.items():
        tries = sum(len(r["marks"]) for r in players.values())
        rids = set().union(*(r["rounds"] for r in players.values()))
        if tries >= 2 and all(m == "missed" for r in players.values() for m in r["marks"]):
            add("nobody", need, "", sample, tries, rids)
        # a player meets it when most of its tries are met; the others never do
        meets = [p for p, r in players.items() if r["marks"].count("met") * 2 > len(r["marks"])]
        never = [p for p, r in players.items() if "met" not in r["marks"]]
        if len(meets) == 1 and len(players) > 1 and len(never) == len(players) - 1:
            add("only", need, meets[0], sample, tries, rids)

    out = []
    for (kind, need, who), row in groups.items():
        ask, level = asks.get(need, ("", ""))
        samples = sorted(row["samples"])
        out.append({"kind": kind, "need": need, "ask": ask, "level": level, "player": who,
                    "samples": samples, "tries": row["tries"], "rounds": sorted(row["rounds"]),
                    "text": _say(kind, need, ask, who, samples)})
    order = {"nobody": 0, "only": 1, "flips": 2}
    return sorted(out, key=lambda f: (-len(f["samples"]), order[f["kind"]], f["need"], f["player"]))


def _say(kind: str, need: str, ask: str, who: str, samples: list[str]) -> str:
    what = f"{need} ({ask})" if ask else need
    on = ", ".join(samples)
    if kind == "nobody":
        return f"no player meets {what} on {on}"
    if kind == "only":
        return f"only {who} meets {what} on {on}"
    return f"{who} flips on {what} from try to try on {on}"


def kept(games: Path = parts.GAMES) -> list[str]:
    """The findings we keep: the list lines of games/learned.md, as written."""
    path = games / LEARNED
    if not path.exists():
        return []
    return [line[2:].strip() for line in path.read_text().splitlines() if line.startswith("- ")]


def keep(text: str, games: Path = parts.GAMES) -> list[str]:
    """Add a finding to games/learned.md, once. Returns what is kept."""
    text = " ".join(text.split())
    if not text:
        raise ValueError("say what was found")
    if text in kept(games):
        return kept(games)
    path = games / LEARNED
    body = path.read_text() if path.exists() else HEADER
    path.write_text(body.rstrip("\n") + ("\n\n" if not kept(games) else "\n") + f"- {text}\n")
    return kept(games)


def drop(text: str, games: Path = parts.GAMES) -> list[str]:
    """Take a kept finding out of games/learned.md. Returns what is left."""
    path = games / LEARNED
    if not path.exists():
        return []
    lines = [line for line in path.read_text().splitlines() if line != f"- {text}"]
    path.write_text("\n".join(lines) + "\n")
    return kept(games)


def promote(
    finding: str,
    line: str,
    name: str,
    player_name: str,
    samples: list[str],
    games: Path = parts.GAMES,
    prompts_root: Path = prompts.PROMPTS,
) -> dict:
    """Turn a kept finding into a prompt line: an extract add-on, and the next version of a player that uses it.

    A player has one add-on, so if it already has one, the new add-on is that one with this line after it.
    The line may not name a sample: a rule that only helps one kind of document isn't a rule yet.
    Returns the new add-on's name and the new player's name.
    """
    line = line.strip()
    if not line:
        raise ValueError("write the prompt line")
    for s in samples:
        stem = Path(s).stem.casefold()
        if len(stem) >= 3 and re.search(rf"\b{re.escape(stem)}s?\b", line.casefold()):
            raise ValueError(f"the line names a sample ({stem}): say it so it helps any kind of document")
    old = parts.player(player_name, games)
    before = old.settings.extract.addon
    text = (prompts.read("extract", "addon", before, prompts_root) + "\n\n" + line) if before else line
    prompts.create("extract", "addon", name, text, notes=finding, root=prompts_root)
    new = parts.next_version(player_name, games)
    settings = old.settings.model_copy(deep=True)
    settings.extract.addon = name
    note = f"{player_name} with add-on {name}: {finding}"
    parts.save_player(old.model_copy(update={"name": new, "note": note, "settings": settings}), False, games)
    return {"addon": name, "player": new}
