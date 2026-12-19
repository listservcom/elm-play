"""A round: every player of a game plays every sample a few times. Kept in work/rounds/:

    work/rounds/<id>/round.json                  the game, the players as they played, a batch each
    work/rounds/<id>/verdicts/<judge>/<player>/<run>.json  a judge's verdict on one turn
    work/rounds/<id>/report.md                    the round in readable form (see report.py)

Each player plays as one batch, so a turn is an ordinary run in work/runs/ and every view of a
run works on it. The round only keeps names; how far it got is read from the batches.
"""

import json
import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from play import batch, prompts, runs
from play.ask import ask
from play.game import parts

ROUNDS = Path("work/rounds")
MARKS = ("met", "half", "missed")


def _settled(p: parts.Player) -> parts.Player:
    """A player whose base or add-on names a prompt that is no longer in prompts/ runs the oldest base instead, as
    a player with no base does, and the add-on is left out. The round records what each player ran."""
    s = p.settings.model_copy(deep=True)
    for tool in ("transcribe", "extract"):
        st = getattr(s, tool)
        try:
            prompts.compose(tool, st.base, None)
        except FileNotFoundError:
            st.base = prompts.default_base(tool)
        try:
            prompts.compose(tool, st.base, st.addon)
        except FileNotFoundError:
            st.addon = None
    return p.model_copy(update={"settings": s})


def start(
    game_name: str,
    find_sample: Callable[[str], Path],
    ask_fn=ask,
    root: Path = ROUNDS,
    games: Path = parts.GAMES,
    batches: Path | None = None,
) -> str:
    """Start a round in the background and return its id."""
    g = parts.game(game_name, games)
    if not g.players:
        raise ValueError("the game has no players")
    if not g.samples:
        raise ValueError("the game has no samples")
    for sample in g.samples:  # refuse a missing sample before anything starts
        find_sample(sample)
    players = {name: _settled(parts.player(name, games)) for name in g.players}
    for name, p in players.items():  # a prompt that is still missing after settling is a broken prompts folder
        for tool in ("transcribe", "extract"):
            s = getattr(p.settings, tool)
            try:
                prompts.compose(tool, s.base, s.addon)
            except FileNotFoundError as e:
                raise ValueError(f"player {name}: {e}") from None
    folder = root / f"{datetime.now().strftime('%Y-%m-%d-%H%M%S')}-{g.name}"
    folder.mkdir(parents=True)
    data = {
        "id": folder.name,
        "game": g.name,
        "started": datetime.now().isoformat(timespec="seconds"),
        "samples": g.samples,
        "repeats": g.repeats,
        # the players as they were when they played: a later edit does not change this round
        "players": {name: p.model_dump(mode="json") for name, p in players.items()},
        "batches": {},
    }
    for name, p in players.items():
        data["batches"][name] = batch.start(
            name, g.samples, p.settings, g.repeats, "extract", 2, find_sample, ask_fn, batches
        )
    runs.save(folder / "round.json", data)
    return folder.name


def played(root: Path = ROUNDS) -> set[str]:
    """The players that have played in any round: they don't change any more."""
    return {name for rid in round_ids(root) for name in read(rid, root).get("players", {})}


def judged(root: Path = ROUNDS) -> set[str]:
    """The model judges that have judged in any round: they don't change any more."""
    return {p.name for p in root.glob("*/verdicts/*") if p.is_dir() and p.name != "you"}


def round_ids(root: Path = ROUNDS) -> list[str]:
    return sorted((p.parent.name for p in root.glob("*/round.json")), reverse=True)


def read(round_id: str, root: Path = ROUNDS) -> dict:
    path = root / Path(round_id).name / "round.json"
    if not path.exists():
        raise FileNotFoundError(f"no round called {round_id!r}")
    return json.loads(path.read_text())


def running(round_id: str, root: Path = ROUNDS, batches: Path | None = None) -> bool:
    """Whether any player's batch is still going."""
    for batch_id in read(round_id, root)["batches"].values():
        try:
            if batch.read_batch(batch_id, batches).get("running"):
                return True
        except FileNotFoundError:
            continue
    return False


def clear(round_id: str, root: Path = ROUNDS, batches: Path | None = None) -> int:
    """Clear a round: its runs, its batches and their logs, its verdicts and report. Returns the runs taken.
    A round still playing is refused: stop it first."""
    if running(round_id, root, batches):
        raise ValueError("the round is still playing: stop it first")
    data = read(round_id, root)
    taken = 0
    for t in turns(round_id, root, batches):
        try:
            runs.delete(runs.find(t["run"]))
            taken += 1
        except FileNotFoundError:
            pass  # already swept
    for batch_id in data["batches"].values():
        folder = (batch.BATCHES if batches is None else batches) / Path(batch_id).name
        shutil.rmtree(folder, ignore_errors=True)
        batch.log_path(batch_id, batches).unlink(missing_ok=True)
    shutil.rmtree(root / Path(round_id).name)
    return taken


def stop(round_id: str, root: Path = ROUNDS, batches: Path | None = None) -> bool:
    """Stop every player's batch. Returns True if anything was still going."""
    stopped = False
    for batch_id in read(round_id, root)["batches"].values():
        try:
            stopped = batch.stop(batch_id, batches) or stopped
        except FileNotFoundError:
            continue
    return stopped


def planned(round_id: str, root: Path = ROUNDS, batches: Path | None = None) -> int:
    """How many turns the round will have in all: its tries, less any a batch had to skip."""
    total = 0
    for batch_id in read(round_id, root)["batches"].values():
        try:
            total += sum(f["planned"] for f in batch.info(batch_id, batches)["files"].values())
        except FileNotFoundError:
            continue
    return total


def turns(round_id: str, root: Path = ROUNDS, batches: Path | None = None) -> list[dict]:
    """Every turn of a round so far: player, sample, try number, and its run's state."""
    data = read(round_id, root)
    found = []
    for player, batch_id in data["batches"].items():
        try:
            info = batch.info(batch_id, batches)
        except FileNotFoundError:
            continue  # the batch was swept away
        for sample, entry in info["files"].items():
            for n, r in enumerate(entry["runs"], 1):
                found.append({"player": player, "sample": sample, "n": n, **r})
    return found


def save_verdict(
    round_id: str, player: str, run: str, needs: dict[str, str], note: str = "",
    judge: str = "you", root: Path = ROUNDS, used: list[str] | None = None,
    missing: dict[str, str] | None = None, call: dict | None = None,
) -> None:
    """Save a judge's verdict on one turn: each need ("service/need") met, half or missed, a note, and
    (from a model judge) the ids of the nodes and edges it used, and what each need short of met is missing.
    Each judge keeps its own verdicts."""
    for key, mark in needs.items():
        if mark not in MARKS:
            raise ValueError(f"{key}: mark it {', '.join(MARKS)}")
    read(round_id, root)  # the round must exist
    folder = root / Path(round_id).name / "verdicts" / Path(judge).name / Path(player).name
    data = {"judge": judge, "needs": needs, "note": note}
    if used is not None:
        data["used"] = used
    if missing:
        data["missing"] = missing
    if call:  # a model judge's call: model, reasoning, the temperature really sent, tokens and seconds
        data["call"] = call
    runs.save(folder / f"{Path(run).name}.json", data)


def verdicts(round_id: str, judge: str = "you", root: Path = ROUNDS) -> dict[tuple[str, str], dict]:
    """One judge's verdicts of a round so far, by (player, run)."""
    folder = root / Path(round_id).name / "verdicts" / Path(judge).name
    return {
        (path.parent.name, path.stem): json.loads(path.read_text())
        for path in folder.glob("*/*.json")
    }


def judges(round_id: str, root: Path = ROUNDS) -> list[str]:
    """The judges that have judged anything in a round: you first, then the rest by name."""
    folder = root / Path(round_id).name / "verdicts"
    found = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.exists() else []
    return sorted(found, key=lambda j: (j != "you", j))
