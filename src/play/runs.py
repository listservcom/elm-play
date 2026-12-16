"""Runs: one pass of the steps over one sample, saved as a folder you can open and read.

    work/runs/2026-12-16-0412-bike/
        summary.json          the run at a glance: sample, settings, counts, problems, error
        settings.json         what was chosen
        1-read/
            original.txt      a copy of the sample, as it was
            text.txt          the text the next step used
        4-extract/
            prompt.md         the exact instructions sent
            call.json         everything sent and everything that came back
            graph.json        the graph, in compact view
        error.txt             only when something failed

Steps 2 and 3 (shrink, transcribe) are for images, so a text sample has no folder for them.
Deleting a run is deleting its folder. Deleting work/runs/ starts fresh.
"""

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from play.ask import ask
from play.graph import read_graph
from play.settings import Settings
from play.steps.extract import extract
from play.steps.read import read

RUNS = Path("work/runs")


class Summary(BaseModel):
    """A run at a glance. Saved as summary.json and shown by `play runs`."""

    run: str
    sample: str
    started: str
    settings: Settings
    nodes: int | None = None
    edges: int | None = None
    problems: list[str] = []
    extras: list[str] = []
    seconds: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    error: str = ""


def save(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, BaseModel):
        data = data.model_dump(mode="json")
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2) + "\n")


def new_folder(sample: Path, root: Path = RUNS) -> Path:
    """work/runs/<date>-<time>-<sample name>, with -2, -3 ... if that name is taken."""
    slug = re.sub(r"[^a-z0-9]+", "-", sample.stem.lower()).strip("-") or "sample"
    base = f"{datetime.now():%Y-%m-%d-%H%M}-{slug}"
    folder, n = root / base, 1
    while folder.exists():
        n += 1
        folder = root / f"{base}-{n}"
    folder.mkdir(parents=True)
    return folder


def run_sample(sample: Path, settings: Settings, root: Path = RUNS, ask=ask) -> Path:
    """Run the steps on one sample and save everything. Returns the run's folder."""
    folder = new_folder(sample, root)
    summary = Summary(
        run=folder.name,
        sample=str(sample),
        started=datetime.now().isoformat(timespec="seconds"),
        settings=settings,
    )
    save(folder / "settings.json", settings)

    try:
        text = read(sample)
        (folder / "1-read").mkdir()
        shutil.copy(sample, folder / "1-read" / f"original{sample.suffix.lower()}")
        save(folder / "1-read" / "text.txt", text + "\n")
    except (OSError, ValueError) as e:
        summary.error = f"read: {e}"
    else:
        done = extract(text, settings, ask)
        call = done.call
        save(folder / "4-extract" / "prompt.md", call.instructions)
        save(folder / "4-extract" / "call.json", call)
        summary.seconds = call.seconds
        summary.input_tokens, summary.output_tokens = call.input_tokens, call.output_tokens
        if done.graph:
            save(folder / "4-extract" / "graph.json", done.graph.show("compact") + "\n")
            summary.nodes, summary.edges = len(done.graph.nodes), len(done.graph.edges)
            summary.problems, summary.extras = done.graph.problems(), done.graph.extras()
        if done.error:
            summary.error = f"extract: {done.error}"

    save(folder / "summary.json", summary)
    if summary.error:
        save(folder / "error.txt", summary.error + "\n")
    return folder


def all_runs(root: Path = RUNS) -> list[Summary]:
    """Every saved run, newest first."""
    found = [Summary.model_validate_json(f.read_text()) for f in root.glob("*/summary.json")]
    return sorted(found, key=lambda s: (s.started, s.run), reverse=True)


def find(name: str, root: Path = RUNS) -> Path:
    """A run's folder from its name, or 'last' for the newest run."""
    if name == "last":
        runs = all_runs(root)
        if not runs:
            raise FileNotFoundError("there are no runs yet")
        name = runs[0].run
    folder = root / Path(name).name
    if not (folder / "summary.json").exists():
        raise FileNotFoundError(f"no run called {name!r} in {root}")
    return folder


def graph_of(folder: Path):
    path = folder / "4-extract" / "graph.json"
    return read_graph(path.read_text()) if path.exists() else None


def delete(folder: Path) -> None:
    shutil.rmtree(folder)
