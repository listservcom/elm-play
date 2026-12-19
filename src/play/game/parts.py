"""The parts of a game, as files in games/, kept in git:

    games/<game>.json               a game: goal, services, samples, players, repeats
    games/services/<service>.json   a service: what it is for, and its needs
    games/players/<player>.json     a player: settings, and what it is told up front
    games/answers/<sample>.json     a sample's answer key: service -> need -> answer
    games/judges/<judge>.json       a judge: its model and reasoning, and a note
    games/judges/<judge>.md         the judge's prompt
    games/learned.md                findings we keep

A file's name is its name: nothing inside repeats it. A need counts for a sample only where the
answer key has an answer for it, so a passport is not scored on money.
"""

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from play.settings import Settings

GAMES = Path("games")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")
LEVELS = ("record", "kind", "type")


class Need(BaseModel):
    id: str
    ask: str
    level: str = "record"


class Service(BaseModel):
    name: str = ""
    about: str = ""
    needs: list[Need] = []


class Player(BaseModel):
    name: str = ""
    note: str = ""
    told: str = "nothing"  # what it is told up front: nothing, or a level it is given
    settings: Settings = Field(default_factory=Settings)  # fresh each time: its base is read from prompts/ then


# how much each stat counts towards a player's score, out of the sum of the weights (see score.py)
WEIGHTS = {"insight": 3, "focus": 1, "steadiness": 1, "range": 1, "thrift": 1}


class Game(BaseModel):
    name: str = ""
    goal: str = ""
    services: list[str] = []
    samples: list[str] = []
    players: list[str] = []
    repeats: int = 3
    judge: str = ""  # the model judge this game uses, from games/judges/ ("" for none: you judge)
    weights: dict[str, float] = dict(WEIGHTS)


class Judge(BaseModel):
    name: str = ""
    note: str = ""
    model: str = "gpt-6-luna"
    reasoning: str = "low"
    # asked for; only sent where the model takes it (see play.ask.applied_temperature), and each verdict records what was sent
    temperature: float | None = 0
    prompt: str = ""  # from <judge>.md, beside the settings


Answers = dict[str, dict[str, str]]  # service -> need id -> answer


def _read(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"no file {path}")
    return json.loads(path.read_text())


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _clean(name: str) -> str:
    """A name from the page, safe as a file name: no folders."""
    name = Path(name).name
    if not name or name.startswith("."):
        raise ValueError(f"not a name: {name!r}")
    return name


def new_name(name: str) -> str:
    """A name for something new: letters, digits, dots, dashes, underscores; up to 40."""
    name = name.strip()
    if not NAME.fullmatch(name):
        raise ValueError(f"{name!r}: use letters, digits, '.', '-' or '_' (up to 40)")
    return name


def game_names(root: Path = GAMES) -> list[str]:
    return sorted(p.stem for p in root.glob("*.json"))


def game(name: str, root: Path = GAMES) -> Game:
    name = _clean(name)
    return Game(name=name, **_read(root / f"{name}.json"))


def service(name: str, root: Path = GAMES) -> Service:
    name = _clean(name)
    return Service(name=name, **_read(root / "services" / f"{name}.json"))


def player(name: str, root: Path = GAMES) -> Player:
    name = _clean(name)
    return Player(name=name, **_read(root / "players" / f"{name}.json"))


def judge_names(root: Path = GAMES) -> list[str]:
    return sorted(p.stem for p in (root / "judges").glob("*.json"))


def judge(name: str, root: Path = GAMES) -> Judge:
    name = _clean(name)
    prompt = root / "judges" / f"{name}.md"
    return Judge(name=name, **_read(root / "judges" / f"{name}.json"),
                 prompt=prompt.read_text().strip() if prompt.exists() else "")


def _same_judge(a: Judge, b: Judge) -> bool:
    return (a.model, a.reasoning, a.temperature, a.prompt) == (b.model, b.reasoning, b.temperature, b.prompt)


def save_judge(j: Judge, judged: bool, root: Path = GAMES, create: bool = False) -> None:
    """Save a judge's settings (its prompt stays in <judge>.md). One that has judged is never changed: make the
    next version instead, so every verdict stays true to who gave it. A new judge needs a free name, and no
    judge may take another's settings and prompt."""
    if judged:
        raise ValueError(f"{j.name} has judged, so it can't change: make a new version")
    name = new_name(j.name)
    if create and (root / "judges" / f"{name}.json").exists():
        raise ValueError(f"there is already a judge called {name}")
    for other in judge_names(root):
        if other != name and _same_judge(judge(other, root), j):
            raise ValueError(f"{other} already has these settings and prompt: change one, or make a version")
    _write(root / "judges" / f"{name}.json", j.model_dump(mode="json", exclude={"name", "prompt"}))


def delete_judge(name: str, judged: bool, root: Path = GAMES) -> None:
    """Delete a judge's settings and prompt. One that has judged stays: its verdicts name it. A game that used
    it is left with no model judge (you judge)."""
    name = _clean(name)
    if judged:
        raise ValueError(f"{name} has judged, so it stays: its verdicts name it")
    for g in game_names(root):
        gm = game(g, root)
        if gm.judge == name:
            save_game(gm.model_copy(update={"judge": ""}), root)
    for ext in (".json", ".md"):
        (root / "judges" / f"{name}{ext}").unlink(missing_ok=True)


def next_judge(name: str, root: Path = GAMES) -> str:
    """Copy a judge, settings and prompt, to its next free version, and return the new name."""
    old = judge(name, root)
    taken = set(judge_names(root))
    m = re.fullmatch(r"(.*?)([-_]?)(\d+)\.(\d+)", name)
    stem, sep, major, minor = (m.group(1), m.group(2), int(m.group(3)), int(m.group(4))) if m else (name, "-", 0, 0)
    while True:
        minor += 1
        new = f"{stem}{sep}{major}.{minor}"
        if new not in taken:
            break
    # a copy on purpose: it may match the judge it came from, until it is changed
    _write(root / "judges" / f"{new}.json", old.model_dump(mode="json", exclude={"name", "prompt"}))
    (root / "judges" / f"{new}.md").write_text(old.prompt + "\n")
    return new


def answers(sample: str, root: Path = GAMES) -> Answers:
    path = root / "answers" / f"{_clean(sample)}.json"
    return _read(path) if path.exists() else {}


def service_names(root: Path = GAMES) -> list[str]:
    return sorted(p.stem for p in (root / "services").glob("*.json"))


def player_names(root: Path = GAMES) -> list[str]:
    return sorted(p.stem for p in (root / "players").glob("*.json"))


def save_game(g: Game, root: Path = GAMES) -> None:
    _write(root / f"{new_name(g.name)}.json", g.model_dump(exclude={"name"}))


def save_service(s: Service, root: Path = GAMES) -> None:
    ids = [n.id for n in s.needs]
    if len(ids) != len(set(ids)):
        raise ValueError("two needs have the same id")
    for n in s.needs:
        if n.level not in LEVELS:
            raise ValueError(f"{n.id}: the level is one of {', '.join(LEVELS)}")
    _write(root / "services" / f"{new_name(s.name)}.json", s.model_dump(exclude={"name"}))


def _same_player(a: Player, b: Player) -> bool:
    return a.told == b.told and a.settings.model_dump() == b.settings.model_dump()


def save_player(p: Player, played: bool, root: Path = GAMES, create: bool = False) -> None:
    """Save a player. One that has played in a round is never changed: make the next version instead. A new
    player needs a free name, and no player may take another's settings: the same configuration twice is one
    player, kept once."""
    if played:
        raise ValueError(f"{p.name} has played, so it can't change: make a new version")
    name = new_name(p.name)
    if create and (root / "players" / f"{name}.json").exists():
        raise ValueError(f"there is already a player called {name}")
    for other in player_names(root):
        if other != name and _same_player(player(other, root), p):
            raise ValueError(f"{other} already has these settings: change one, or make a version")
    _write(root / "players" / f"{name}.json", p.model_dump(mode="json", exclude={"name"}))


def copy_player(p: Player, root: Path = GAMES) -> None:
    """Write a player's next version: a copy on purpose, so it may match the one it came from."""
    _write(root / "players" / f"{new_name(p.name)}.json", p.model_dump(mode="json", exclude={"name"}))


def next_version(name: str, root: Path = GAMES) -> str:
    """The next free version of a player's name: plain-0.0 -> plain-0.1, events -> events-0.1."""
    m = re.fullmatch(r"(.*?)([-_]?)(\d+)\.(\d+)", name)
    if m:  # keep the separator the name already has
        stem, sep, major, minor = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    else:
        stem, sep, major, minor = name, "-", 0, 0
    taken = set(player_names(root))
    while True:
        minor += 1
        candidate = f"{stem}{sep}{major}.{minor}"
        if candidate not in taken:
            return candidate


def save_answers(sample: str, data: Answers, root: Path = GAMES) -> None:
    _write(root / "answers" / f"{_clean(sample)}.json", data)


def needs_for(g: Game, sample: str, root: Path = GAMES) -> list[tuple[Service, Need, str]]:
    """The needs that count for one sample in a game: each with its service and its answer."""
    key = answers(sample, root)
    found = []
    for name in g.services:
        s = service(name, root)
        for need in s.needs:
            answer = key.get(name, {}).get(need.id, "")
            if answer:
                found.append((s, need, answer))
    return found
