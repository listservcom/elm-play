"""Sets and batches: run a group of samples several times, to see what holds still.

    work/sets/<name>.json            a named list of sample names
    work/batches/<id>/batch.json     one batch: which set, the settings, and the runs it made

A batch runs every file once in full. The other repeats start from extract and reuse that first
run's pages and text (repeat_from "extract"), or run the whole pipeline again (repeat_from "read").
The runs are ordinary runs in work/runs/, so every view of a run works on them. batch.json only
keeps the names, so progress is read from each run's summary.
"""

import json
import re
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from play import runs, stability
from play.ask import ask
from play.settings import Settings

SETS = Path("work/sets")
BATCHES = Path("work/batches")
SET_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,39}")
MAX_REPEATS = 20


def set_names(root: Path | None = None) -> list[str]:
    root = SETS if root is None else root
    return sorted(p.stem for p in root.glob("*.json"))


def read_set(name: str, root: Path | None = None) -> list[str]:
    path = (SETS if root is None else root) / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"no set called {name!r}")
    return json.loads(path.read_text())["files"]


def write_set(name: str, files: list[str], root: Path | None = None) -> None:
    root = SETS if root is None else root
    if not SET_NAME.fullmatch(name.strip()):
        raise ValueError(
            "a set name is 1 to 40 letters, numbers, spaces, dots, dashes or underscores"
        )
    seen: list[str] = []
    for f in files:
        base = Path(str(f)).name
        if base and base not in seen:
            seen.append(base)
    runs.save(root / f"{name.strip()}.json", {"name": name.strip(), "files": seen})


def delete_set(name: str, root: Path | None = None) -> None:
    read_set(name, root)
    ((SETS if root is None else root) / f"{name}.json").unlink()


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
    pool = ThreadPoolExecutor(data["concurrency"])

    def save() -> None:
        runs.save(folder / "batch.json", data)

    def one(file: str, origin: Path | None = None, start: str = "read") -> Path:
        def noted(run_folder: Path) -> None:
            with lock:
                data["files"][file]["runs"].append(run_folder.name)
                save()

        return runs.run_sample(
            samples[file], settings, ask=ask_fn, on_folder=noted, origin=origin, start=start
        )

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
            fn(*args)
        except Exception as e:  # a failed run is in its own summary; keep the batch going
            with lock:
                data.setdefault("errors", []).append(f"{type(e).__name__}: {e}")
                save()
        finally:
            with lock:
                pending[0] -= 1
                if pending[0] == 0:
                    finished.set()

    def submit(fn, *args) -> None:
        with lock:
            pending[0] += 1
        pool.submit(task, fn, *args)

    for file in samples:
        submit(first_then_repeats, file)
    finished.wait()
    pool.shutdown()
    with lock:
        data["running"] = False
        save()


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
        numbers = stability.combine(graphs_of(entry["runs"]))
        out["files"][file] = {
            "runs": found,
            "planned": planned,
            "skipped": entry.get("skipped", 0),
            "stable": numbers["stable"],
            "oneoffs": numbers["oneoffs"],
        }
    return out
