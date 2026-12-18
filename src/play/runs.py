"""Runs: one pass of the steps over one sample, saved as a folder you can open and read.

    work/runs/2026-12-16-0412-receipt/
        summary.json          the run at a glance: sample, settings, counts, problems, error
        settings.json         what was chosen, step by step
        1-read/
            original.jpg      a copy of the sample, as it was
            text.txt          the text, when the file had text
            page-1.jpg        the pages, when the file was a photo or a scan
        2-compress/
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

A sample with text skips compress and transcribe, so it has no 2- or 3- folder.
Deleting a run is deleting its folder. Deleting work/runs/ starts fresh.
"""

import json
import re
import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from play import prompts
from play.ask import Call, ask
from play.graph import read_graph
from play.pages import Page
from play.settings import Settings
from play.tools.compress import compress
from play.tools.extract import extract
from play.tools.read import read
from play.tools.transcribe import transcribe, unclear_count

RUNS = Path("work/runs")
ARCHIVE = Path("work/archive")  # archived runs wait here until deleted for good
FOLDERS = {
    "read": "1-read",
    "compress": "2-compress",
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
    reused: list[str] = []
    """Steps copied from an earlier run instead of being run again."""
    reused_from: str = ""
    batch: str = ""
    """The batch that made this run, if any. Batch runs stay out of the normal runs list."""
    prompts_used: dict = {}
    """The prompt this run sent, per tool: the id and name of its base and add-on."""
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
    reread: bool = False
    """True when the transcription was read again at its original size."""
    transcribe_tries: int = 0
    """How many times the sample was transcribed: 1, or 2 when it was read again."""
    transcribe_from: str = ""
    """Which pages the final transcript came from: 'compressed' or 'original'."""

    def add(self, call: Call) -> None:
        self.seconds = round(self.seconds + call.seconds, 2)
        self.input_tokens += call.input_tokens or 0
        self.output_tokens += call.output_tokens or 0


LOG = "log.jsonl"  # the events of one run, in its folder; the studio reads them with the run


def log_run(folder: Path, level: str, msg: str, tool: str | None = None) -> None:
    """Add one event to a run's log: its start, each step, its problems and its end."""
    line = {"t": datetime.now().isoformat(timespec="seconds"), "level": level, "tool": tool, "msg": msg}
    with (folder / LOG).open("a") as f:
        f.write(json.dumps(line) + "\n")


def read_run_log(folder: Path) -> list[dict]:
    """The events of a run, newest first."""
    path = folder / LOG
    if not path.exists():
        return []
    found = []
    for line in path.read_text().splitlines():
        try:
            found.append(json.loads(line))
        except json.JSONDecodeError:
            pass  # a line cut short while it was being written
    return found[::-1]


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


def new_folder(sample: Path, root: Path | None = None) -> Path:
    """work/runs/<date>-<time>-<sample name>, with -2, -3 ... if that name is taken."""
    root = RUNS if root is None else root
    slug = re.sub(r"[^a-z0-9]+", "-", sample.stem.lower()).strip("-") or "sample"
    base = f"{datetime.now():%Y-%m-%d-%H%M}-{slug}"
    folder, n = root / base, 1
    while True:  # mkdir is the check, so two runs started together never get the same folder
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:
            n += 1
            folder = root / f"{base}-{n}"


ORDER = ["read", "compress", "transcribe", "extract"]
"""The steps, in the order they run."""


def pages_in(folder: Path) -> list[Page]:
    """The pages saved in a step's folder, ready to send on."""
    if not folder.is_dir():
        return []
    return [
        Page(f.name, "image/png" if f.suffix == ".png" else "image/jpeg", f.read_bytes())
        for f in sorted(folder.glob("page-*"))
    ]


def from_origin(origin: Path, start: str) -> tuple[str | None, list[Page]]:
    """What an earlier run left for the step `start` to use: its text, and its pages."""
    read_dir = origin / FOLDERS["read"]
    if start == "compress":
        return None, pages_in(read_dir)
    if start == "transcribe":
        return None, pages_in(origin / FOLDERS["compress"])
    transcript = origin / FOLDERS["transcribe"] / "text.txt"
    text_file = transcript if transcript.exists() else read_dir / "text.txt"
    text = text_file.read_text().strip() if text_file.exists() else None
    return text, pages_in(origin / FOLDERS["compress"])


def check_origin(origin: Path, start: str) -> None:
    """Refuse a start the earlier run can't support. Checked before any folder is made."""
    if start not in ORDER or start == "read":
        raise ValueError(f"start from compress, transcribe or extract, not {start!r}")
    text, pages = from_origin(origin, start)
    if start in ("compress", "transcribe") and not pages:
        raise ValueError(f"run {origin.name} has no pages to {start}")
    if start == "extract" and text is None:
        raise ValueError(f"run {origin.name} has no text to extract from")


def reuse(origin: Path, folder: Path, start: str, settings: Settings) -> list[str]:
    """Copy the steps before `start` from an earlier run. A reused compress or transcribe keeps
    the settings it ran with, so the new run's settings show what really happened."""
    origin_settings = Settings.model_validate_json((origin / "settings.json").read_text())
    copied = []
    for tool in ORDER[: ORDER.index(start)]:
        src = origin / FOLDERS[tool]
        if src.is_dir():
            shutil.copytree(src, folder / FOLDERS[tool])
            copied.append(tool)
            if tool in ("compress", "transcribe"):
                setattr(settings, tool, getattr(origin_settings, tool))
    return copied


class RunCancelled(Exception):
    """Raised before a step when its run was asked to stop."""


_ACTIVE: set[str] = set()
_CANCEL: set[str] = set()


def request_cancel(name: str) -> bool:
    """Ask a running run to stop before its next step. Returns False if no such run is going.

    A step already calling a model finishes first: we cannot interrupt the call itself.
    """
    if name not in _ACTIVE:
        return False
    _CANCEL.add(name)
    return True


def run_sample(
    sample: Path,
    settings: Settings,
    root: Path | None = None,
    ask=ask,
    on_folder: Callable[[Path], None] | None = None,
    origin: Path | None = None,
    start: str = "read",
    batch: str = "",
) -> Path:
    """Run the steps on one sample and save everything. Returns the run's folder.

    With origin and start (compress, transcribe or extract), the steps before start are copied
    from the earlier run at origin, and only the steps from start on are run.
    on_folder is called as soon as the folder exists, so a caller can point at the run while it
    goes. The summary is saved after each tool, with running set until the end.
    """
    if origin is not None:
        check_origin(origin, start)
    folder = new_folder(sample, RUNS if root is None else root)
    settings = settings.model_copy(deep=True)
    copied = reuse(origin, folder, start, settings) if origin is not None else []
    earlier_pages = (
        Summary.model_validate_json((origin / "summary.json").read_text()).pages if origin else 0
    )
    summary = Summary(
        run=folder.name,
        sample=str(sample),
        started=datetime.now().isoformat(timespec="seconds"),
        settings=settings,
        steps=copied,
        reused=copied,
        reused_from=origin.name if origin else "",
        batch=batch,
        prompts_used=prompts.record(settings),
        pages=earlier_pages,
        running=True,
    )
    save(folder / "settings.json", settings)
    save(folder / "summary.json", summary)
    log_run(folder, "info", "run started")
    _ACTIVE.add(folder.name)  # before on_folder, so a stop asked for at once is taken
    if on_folder:
        on_folder(folder)
    try:
        go(sample, settings, folder, summary, ask, start, origin)
    except RunCancelled:
        summary.error = summary.error or "stopped by you before the next step"
        log_run(folder, "info", "run stopped by you")
    except Exception as e:  # anything unexpected still ends up in the run, not a crash
        summary.error = summary.error or f"{type(e).__name__}: {e}"
        log_run(folder, "error", str(e) or type(e).__name__)
    finally:
        _ACTIVE.discard(folder.name)
        _CANCEL.discard(folder.name)
    for problem in summary.problems:
        log_run(folder, "warn", problem)
    log_run(folder, "info", "run finished")
    summary.running = False
    save(folder / "summary.json", summary)
    if summary.error:
        save(folder / "error.txt", summary.error + "\n")
    return folder


def close_stale(root: Path = RUNS) -> list[str]:
    """Close runs still marked running from a server that stopped. Returns their names.

    Runs live inside the server process, so when a server stops mid-run the run's record stays
    marked running forever. Call this when a server starts: none of its runs can be going yet.
    """
    closed = []
    if not root.exists():
        return closed
    for folder in sorted(root.iterdir()):
        path = folder / "summary.json"
        if not path.exists():
            continue
        summary = Summary.model_validate_json(path.read_text())
        if not summary.running:
            continue
        summary.running = False
        summary.error = summary.error or "the studio stopped during this run"
        log_run(folder, "error", "the studio stopped during this run")
        log_run(folder, "info", "run finished")
        save(path, summary)
        save_error = folder / "error.txt"
        if not save_error.exists():
            save_error.write_text(summary.error + "\n")
        closed.append(folder.name)
    return closed


def go(
    sample: Path,
    settings: Settings,
    folder: Path,
    summary: Summary,
    ask,
    start: str = "read",
    origin: Path | None = None,
) -> None:
    """The steps in order, from `start`. Each saves what it made; a failure stops the run there."""

    def begin(tool: str) -> None:
        if folder.name in _CANCEL:
            raise RunCancelled()
        log_run(folder, "info", "step started", tool)
        summary.steps.append(tool)
        save(folder / "summary.json", summary)  # so the studio can show progress

    def failed(tool: str, message: str) -> None:
        log_run(folder, "error", message, tool)
        summary.error = f"{tool}: {message}"

    # 1 read: from the sample, or what the earlier run left
    if start == "read":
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
        text, pages = got.text, got.pages
        summary.pages = len(pages)
    else:
        text, pages = from_origin(origin, start)

    # 2 compress
    raw = pages
    if pages and start in ("read", "compress"):
        begin("compress")
        here = folder / FOLDERS["compress"]
        pages = compress(raw, settings.compress)
        save_pages(here, pages)
        sizes = [
            {"page": a.name, "before": a.size(), "after": b.size()}
            for a, b in zip(raw, pages, strict=True)
        ]
        save(here / "sizes.json", sizes)

    # 3 transcribe
    used = pages  # the pages the text came from; a re-read changes them to the originals
    if pages and start in ("read", "compress", "transcribe"):
        begin("transcribe")
        here = folder / FOLDERS["transcribe"]
        done = transcribe(pages, settings.transcribe, ask)
        save(here / "prompt.md", done.call.instructions)
        save(here / "call.json", done.call)
        summary.add(done.call)
        if done.error:
            return failed("transcribe", done.error)
        text = done.text
        summary.transcribe_tries = 1
        summary.transcribe_from = "compressed"
        again_at = settings.transcribe.retry_unclear
        if again_at and unclear_count(text) >= again_at:
            # read it again from the original pages, which are bigger and sharper than the compressed ones
            originals = (
                pages_in(origin / FOLDERS["read"])
                if origin is not None and (origin / FOLDERS["read"]).is_dir()
                else raw
            ) or raw
            again = transcribe(originals, settings.transcribe, ask)
            save(here / "reread-call.json", again.call)
            summary.add(again.call)
            if again.error:
                summary.problems.append(f"re-read failed, kept the first reading: {again.error}")
            else:
                save(here / "first.txt", text + "\n")
                text, used = again.text, originals
                summary.reread = True
                summary.transcribe_tries = 2
                summary.transcribe_from = "original"
        save(here / "text.txt", text + "\n")

    # 4 extract
    begin("extract")
    here = folder / FOLDERS["extract"]
    done = extract(text or "", settings.extract, used, ask)
    save(here / "prompt.md", done.call.instructions)
    save(here / "call.json", done.call)
    summary.add(done.call)
    if done.graph:
        save(here / "graph.json", done.graph.show("compact") + "\n")
        summary.nodes, summary.edges = len(done.graph.nodes), len(done.graph.edges)
        summary.problems, summary.extras = done.graph.problems(), done.graph.extras()
    if done.error:
        failed("extract", done.error)


def all_runs(root: Path | None = None) -> list[Summary]:
    """Every saved run, newest first. Runs saved in an older shape are left out."""
    root = RUNS if root is None else root
    found = []
    for f in root.glob("*/summary.json"):
        try:
            found.append(Summary.model_validate_json(f.read_text()))
        except ValidationError:
            pass
    return sorted(found, key=lambda s: (s.started, s.run), reverse=True)


def old_runs(root: Path | None = None) -> list[Path]:
    """Run folders saved in an older shape, which `play runs` can't show."""
    root = RUNS if root is None else root
    shown = {s.run for s in all_runs(root)}
    return [f.parent for f in root.glob("*/summary.json") if f.parent.name not in shown]


def find(name: str, root: Path | None = None) -> Path:
    """A run's folder from its name, or 'last' for the newest run."""
    root = RUNS if root is None else root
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


def archive(folder: Path) -> None:
    """Move a run out of the runs list into work/archive/. Nothing is lost."""
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    shutil.move(str(folder), str(ARCHIVE / folder.name))


def restore(folder: Path) -> None:
    """Move an archived run back into the runs list. A run with the same name is never overwritten."""
    target = RUNS / folder.name
    if target.exists():
        raise FileExistsError(f"a run called {folder.name!r} is already in the runs list")
    RUNS.mkdir(parents=True, exist_ok=True)
    shutil.move(str(folder), str(target))


def archived_runs() -> list[Summary]:
    """Archived runs, newest first."""
    return all_runs(ARCHIVE)
