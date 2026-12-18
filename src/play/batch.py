"""Batches: run some samples several times with one settings choice, to see what holds still.
A round of a game plays as one batch per player (see play/game/round.py).

    work/batches/<id>/batch.json     one batch: its name, the settings, and the runs it made

A batch runs every file once in full. The other repeats start from extract and reuse that first
run's pages and text (repeat_from "extract"), or run the whole pipeline again (repeat_from "read").
The runs are ordinary runs in work/runs/, so every view of a run works on them. batch.json only
keeps the names, so progress is read from each run's summary.

Each batch also writes a log, one JSON line per event, in work/logs/<id>.jsonl:
    {"t": time, "level": info|warn|error, "file": ..., "n": which repeat, "tool": ..., "msg": ...}
"""

import json
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from play import prompts, runs, stability
from play.ask import ask
from play.settings import Settings

BATCHES = Path("work/batches")
MAX_REPEATS = 20
_STOPPED: set[str] = set()  # batches asked to stop: their turns not yet started don't start


def stop(batch_id: str, root: Path | None = None) -> bool:
    """Stop a batch: runs not yet started don't start, and running ones stop before their next step.
    Returns False if the batch is not running."""
    data = read_batch(batch_id, root)
    if not data.get("running"):
        return False
    _STOPPED.add(data["id"])
    for entry in data["files"].values():
        for name in entry["runs"]:
            runs.request_cancel(name)
    return True


def close_stale(root: Path | None = None) -> list[str]:
    """Close batches still marked running from a studio that stopped. Returns their ids.

    A batch's threads live inside the studio process, so when it stops the batch stays marked
    running forever, and a round playing it never ends. Call this when the studio starts.
    """
    root = BATCHES if root is None else root
    closed = []
    if not root.exists():
        return closed
    for folder in sorted(root.iterdir()):
        path = folder / "batch.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        if not data.get("running"):
            continue
        data["running"] = False
        data["stopped"] = True
        data.setdefault("errors", []).append("the studio stopped during this batch")
        runs.save(path, data)
        closed.append(folder.name)
    return closed


_log_lock = threading.Lock()


def log_path(batch_id: str, root: Path | None = None) -> Path:
    root = BATCHES if root is None else root
    return root.parent / "logs" / f"{Path(batch_id).name}.jsonl"


def log(
    root: Path,
    batch_id: str,
    level: str,
    msg: str,
    file: str | None = None,
    n: int | None = None,
    tool: str | None = None,
) -> None:
    """Add one event to a batch's log."""
    line = {
        "t": datetime.now().isoformat(timespec="seconds"),
        "level": level,
        "file": file,
        "n": n,
        "tool": tool,
        "msg": msg,
    }
    path = log_path(batch_id, root)
    with _log_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(line) + "\n")


def batch_ids(root: Path | None = None) -> list[str]:
    root = BATCHES if root is None else root
    return sorted((p.parent.name for p in root.glob("*/batch.json")), reverse=True)


def read_batch(batch_id: str, root: Path | None = None) -> dict:
    path = (BATCHES if root is None else root) / Path(batch_id).name / "batch.json"
    if not path.exists():
        raise FileNotFoundError(f"no batch called {batch_id!r}")
    return json.loads(path.read_text())


def start(
    set_name: str,
    files: list[str],
    settings: Settings,
    repeats: int,
    repeat_from: str,
    concurrency: int,
    find_sample: Callable[[str], Path],
    ask_fn=ask,
    root: Path | None = None,
) -> str:
    """Start a batch in the background and return its id."""
    root = BATCHES if root is None else root
    if not files:
        raise ValueError("the set has no files")
    if repeat_from not in ("extract", "read"):
        raise ValueError("repeat from extract or read")
    repeats = max(1, min(MAX_REPEATS, int(repeats)))
    concurrency = max(1, min(4, int(concurrency)))
    samples = {f: find_sample(f) for f in files}  # refuses a missing file before anything starts
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    folder, n = root / f"{stamp}-{set_name}", 1
    while True:
        try:
            folder.mkdir(parents=True)
            break
        except FileExistsError:
            n += 1
            folder = root / f"{stamp}-{set_name}-{n}"
    data = {
        "id": folder.name,
        "set": set_name,
        "started": datetime.now().isoformat(timespec="seconds"),
        "settings": settings.model_dump(mode="json"),
        "repeats": repeats,
        "repeat_from": repeat_from,
        "concurrency": concurrency,
        "prompts_used": prompts.record(settings),
        "running": True,
        "files": {f: {"runs": [], "skipped": 0} for f in files},
    }
    runs.save(folder / "batch.json", data)
    threading.Thread(
        target=work, args=(folder, data, samples, settings, ask_fn), daemon=True
    ).start()
    return folder.name


def work(folder: Path, data: dict, samples: dict[str, Path], settings: Settings, ask_fn) -> None:
    lock = threading.Lock()
    pending = [0]
    finished = threading.Event()
    # samples work through their local steps together; the gate below limits the model calls for the whole batch
    pool = ThreadPoolExecutor(8)
    gate = threading.BoundedSemaphore(data["concurrency"])

    def gated_ask(*args, **kwargs):
        # a run queued for a model slot gives up when its batch is stopped, instead of calling anyway
        while not gate.acquire(timeout=0.5):
            if data["id"] in _STOPPED:
                raise runs.RunCancelled()
        try:
            if data["id"] in _STOPPED:
                raise runs.RunCancelled()
            return ask_fn(*args, **kwargs)
        finally:
            gate.release()

    def save() -> None:
        runs.save(folder / "batch.json", data)

    def note(level: str, msg: str, file=None, n=None, tool=None) -> None:
        log(folder.parent, data["id"], level, msg, file, n, tool)

    def report(run_folder: Path, file: str, n: int | None) -> None:
        """What a finished run did, as events: each model call, then anything wrong."""
        s = runs.Summary.model_validate_json((run_folder / "summary.json").read_text())
        for tool in ("transcribe", "extract"):
            made = run_folder / runs.FOLDERS[tool] / "call.json"
            if tool in s.reused or not made.exists():
                continue
            call = json.loads(made.read_text())
            if not call.get("error"):
                note(
                    "info",
                    f"{call['input_tokens']} in / {call['output_tokens']} out · {call['seconds']} s",
                    file,
                    n,
                    tool,
                )
        for problem in s.problems:
            note("warn", problem, file, n, "extract")
        if s.error:
            tool, _, rest = s.error.partition(": ")
            note("error", (rest or s.error).splitlines()[0], file, n, tool)
        elif s.nodes is not None:
            note("info", f"done · {s.nodes} nodes · {s.edges} edges", file, n)

    def one(file: str, origin: Path | None = None, start: str = "read") -> Path:
        mine: dict[str, int] = {}

        def noted(run_folder: Path) -> None:
            with lock:
                found = data["files"][file]["runs"]
                found.append(run_folder.name)
                mine["n"] = len(found)
                save()
            note("info", "started" + (f" from {start}" if start != "read" else ""), file, mine["n"])

        done = runs.run_sample(
            samples[file],
            settings,
            ask=gated_ask,
            on_folder=noted,
            origin=origin,
            start=start,
            batch=data["id"],
        )
        report(done, file, mine.get("n"))
        return done

    def first_then_repeats(file: str) -> None:
        first = one(file)
        left = data["repeats"] - 1
        if left <= 0:
            return
        if data["repeat_from"] == "extract":
            try:
                runs.check_origin(first, "extract")
            except ValueError:  # the first run left nothing to reuse
                with lock:
                    data["files"][file]["skipped"] = left
                    save()
                return
            for _ in range(left):
                submit(one, file, first, "extract")
        else:
            for _ in range(left):
                submit(one, file)

    def task(fn, *args) -> None:
        try:
            if data["id"] in _STOPPED:  # asked to stop: this run never starts
                return
            fn(*args)
        except Exception as e:  # a failed run is in its own summary; keep the batch going
            with lock:
                data.setdefault("errors", []).append(f"{type(e).__name__}: {e}")
                save()
            note("error", f"{type(e).__name__}: {e}")
        finally:
            with lock:
                pending[0] -= 1
                if pending[0] == 0:
                    finished.set()

    def submit(fn, *args) -> None:
        with lock:
            pending[0] += 1
        pool.submit(task, fn, *args)

    note("info", f"batch started · {len(samples)} files × {data['repeats']}")
    for file in samples:
        submit(first_then_repeats, file)
    finished.wait()
    pool.shutdown()
    with lock:
        data["running"] = False
        if data["id"] in _STOPPED:
            data["stopped"] = True
            _STOPPED.discard(data["id"])
        save()
    note("info", "batch stopped" if data.get("stopped") else "batch done")


def graphs_of(runs_made: list[str]) -> list:
    """The graphs of the finished runs that have one."""
    found = []
    for name in runs_made:
        try:
            folder = runs.find(name)
            summary = runs.Summary.model_validate_json((folder / "summary.json").read_text())
        except (FileNotFoundError, ValueError):
            continue
        graph = None if summary.running else runs.graph_of(folder)
        if graph is not None:
            found.append(graph)
    return found


def stable(batch_id: str, file: str, batches: Path | None = None) -> dict:
    """What held still across one file's runs in a batch, with the items of every run combined."""
    data = read_batch(batch_id, batches)
    if file not in data["files"]:
        raise FileNotFoundError(f"{file!r} is not in batch {batch_id!r}")
    return stability.combine(graphs_of(data["files"][file]["runs"]))


def info(batch_id: str, batches: Path | None = None) -> dict:
    """A batch with the state of every run in it, and how many runs are still to come."""
    data = read_batch(batch_id, batches)
    out = dict(data)
    out["files"] = {}
    for file, entry in data["files"].items():
        found = []
        for name in entry["runs"]:
            try:
                s = runs.Summary.model_validate_json((runs.find(name) / "summary.json").read_text())
            except (FileNotFoundError, ValueError):
                continue  # a run that was swept away
            found.append(
                {
                    "run": s.run,
                    "running": s.running,
                    "error": s.error,
                    "steps": s.steps,
                    "nodes": s.nodes,
                    "edges": s.edges,
                    "problems": s.problems,
                    "input_tokens": s.input_tokens,
                    "output_tokens": s.output_tokens,
                    "seconds": s.seconds,
                }
            )
        planned = data["repeats"] - entry.get("skipped", 0)
        if data.get("stopped"):  # a stopped batch plans only the runs it made
            planned = len(found)
        numbers = stability.combine(graphs_of(entry["runs"]))
        out["files"][file] = {
            "runs": found,
            "planned": planned,
            "skipped": entry.get("skipped", 0),
            "stable": numbers["stable"],
            "oneoffs": numbers["oneoffs"],
        }
    return out
