"""Runs: one pass of the steps over one sample, saved as a folder you can open and read.

    work/runs/2026-12-16-0412-receipt/
        summary.json          the run at a glance: sample, settings, counts, problems, error
        settings.json         what was chosen, step by step
        1-read/
            original.jpg      a copy of the sample, as it was
            text.txt          the text, when the file had text
            page-1.jpg        the pages, when the file was a photo or a scan
        2-shrink/
            page-1.jpg        the smaller pages that are sent to models
            sizes.json        each page's size before and after
        3-transcribe/
            prompt.md         the exact instructions sent
            call.json         everything sent and everything that came back
            text.txt          the text the model read from the pages
        4-extract/
            prompt.md, call.json
            graph.json        the graph, in compact view
        error.txt             only when something failed

A sample with text skips shrink and transcribe, so it has no 2- or 3- folder.
Deleting a run is deleting its folder. Deleting work/runs/ starts fresh.
"""

import json
import re
import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from play.ask import Call, ask
from play.graph import read_graph
from play.pages import Page
from play.settings import Settings
from play.steps.extract import extract
from play.steps.read import read
from play.steps.shrink import shrink
from play.steps.transcribe import transcribe

RUNS = Path("work/runs")
FOLDERS = {
    "read": "1-read",
    "shrink": "2-shrink",
    "transcribe": "3-transcribe",
    "extract": "4-extract",
}


class Summary(BaseModel):
    """A run at a glance. Saved as summary.json and shown by `play runs`."""

    run: str
    sample: str
    started: str
    settings: Settings
    steps: list[str] = []
    """The steps that ran, in order."""
    pages: int = 0
    nodes: int | None = None
    edges: int | None = None
    problems: list[str] = []
    extras: list[str] = []
    seconds: float = 0.0
    """Time spent waiting for models, all calls together."""
    input_tokens: int = 0
    output_tokens: int = 0
    error: str = ""
    running: bool = False
    """True while the steps are still going."""

    def add(self, call: Call) -> None:
        self.seconds = round(self.seconds + call.seconds, 2)
        self.input_tokens += call.input_tokens or 0
        self.output_tokens += call.output_tokens or 0


def save(path: Path, data: object) -> None:
    """Write a file whole: it is written beside the target and then renamed, so a reader (the
    studio, while a run is going) never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, BaseModel):
        data = data.model_dump(mode="json")
    tmp = path.with_name(path.name + ".tmp")
    if isinstance(data, bytes):
        tmp.write_bytes(data)
    else:
        tmp.write_text(data if isinstance(data, str) else json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def save_pages(folder: Path, pages: list[Page]) -> None:
    for p in pages:
        save(folder / p.name, p.data)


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


def run_sample(
    sample: Path,
    settings: Settings,
    root: Path | None = None,
    ask=ask,
    on_folder: Callable[[Path], None] | None = None,
) -> Path:
    """Run the steps on one sample and save everything. Returns the run's folder.

    on_folder is called as soon as the folder exists, so a caller can point at the run while it
    goes. The summary is saved after each step, with running set until the end.
    """
    folder = new_folder(sample, RUNS if root is None else root)
    summary = Summary(
        run=folder.name,
        sample=str(sample),
        started=datetime.now().isoformat(timespec="seconds"),
        settings=settings,
        running=True,
    )
    save(folder / "settings.json", settings)
    save(folder / "summary.json", summary)
    if on_folder:
        on_folder(folder)
    try:
        go(sample, settings, folder, summary, ask)
    except Exception as e:  # anything unexpected still ends up in the run, not a crash
        summary.error = summary.error or f"{type(e).__name__}: {e}"
    summary.running = False
    save(folder / "summary.json", summary)
    if summary.error:
        save(folder / "error.txt", summary.error + "\n")
    return folder


def go(sample: Path, settings: Settings, folder: Path, summary: Summary, ask) -> None:
    """The steps in order. Each saves what it made; a failure stops the run there."""

    def begin(step: str) -> None:
        summary.steps.append(step)
        save(folder / "summary.json", summary)  # so the studio can show progress

    def failed(step: str, message: str) -> None:
        summary.error = f"{step}: {message}"

    # 1 read
    begin("read")
    here = folder / FOLDERS["read"]
    try:
        got = read(sample)
    except (OSError, ValueError) as e:
        return failed("read", str(e))
    save(here / f"original{sample.suffix.lower()}", sample.read_bytes())
    if got.text is not None:
        save(here / "text.txt", got.text + "\n")
    save_pages(here, got.pages)
    text, pages = got.text, []
    summary.pages = len(got.pages)

    if got.pages:
        # 2 shrink
        begin("shrink")
        here = folder / FOLDERS["shrink"]
        pages = shrink(got.pages, settings.shrink)
        save_pages(here, pages)
        sizes = [
            {"page": a.name, "before": a.size(), "after": b.size()}
            for a, b in zip(got.pages, pages, strict=True)
        ]
        save(here / "sizes.json", sizes)

        # 3 transcribe
        begin("transcribe")
        here = folder / FOLDERS["transcribe"]
        done = transcribe(pages, settings.transcribe, ask)
        save(here / "prompt.md", done.call.instructions)
        save(here / "call.json", done.call)
        summary.add(done.call)
        if done.error:
            return failed("transcribe", done.error)
        save(here / "text.txt", done.text + "\n")
        text = done.text

    # 4 extract
    begin("extract")
    here = folder / FOLDERS["extract"]
    done = extract(text or "", settings.extract, pages, ask)
    save(here / "prompt.md", done.call.instructions)
    save(here / "call.json", done.call)
    summary.add(done.call)
    if done.graph:
        save(here / "graph.json", done.graph.show("compact") + "\n")
        summary.nodes, summary.edges = len(done.graph.nodes), len(done.graph.edges)
        summary.problems, summary.extras = done.graph.problems(), done.graph.extras()
    if done.error:
        failed("extract", done.error)


def all_runs(root: Path = RUNS) -> list[Summary]:
    """Every saved run, newest first. Runs saved in an older shape are left out."""
    found = []
    for f in root.glob("*/summary.json"):
        try:
            found.append(Summary.model_validate_json(f.read_text()))
        except ValidationError:
            pass
    return sorted(found, key=lambda s: (s.started, s.run), reverse=True)


def old_runs(root: Path = RUNS) -> list[Path]:
    """Run folders saved in an older shape, which `play runs` can't show."""
    shown = {s.run for s in all_runs(root)}
    return [f.parent for f in root.glob("*/summary.json") if f.parent.name not in shown]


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
    path = folder / FOLDERS["extract"] / "graph.json"
    return read_graph(path.read_text()) if path.exists() else None


def delete(folder: Path) -> None:
    shutil.rmtree(folder)
