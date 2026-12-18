"""Sweep the slate clean: runs, the archive, batches, logs and rounds go. Samples, prompts (with
their versions) and games stay. A run, batch or round that is still going is left alone."""

import json
import shutil
from pathlib import Path

from play import batch, runs


def running_batches() -> set[str]:
    found = set()
    for batch_id in batch.batch_ids():
        if batch.read_batch(batch_id).get("running"):
            found.add(batch_id)
    return found


def clear_runs(root: Path) -> tuple[int, int]:
    gone = kept = 0
    for folder in sorted(root.glob("*")) if root.exists() else []:
        summary = folder / "summary.json"
        if summary.exists() and json.loads(summary.read_text()).get("running"):
            kept += 1
            continue
        shutil.rmtree(folder) if folder.is_dir() else folder.unlink()
        gone += 1
    return gone, kept


def sweep() -> dict:
    live = running_batches()
    done = {"runs": 0, "archived": 0, "batches": 0, "logs": 0, "rounds": 0, "kept": 0}
    done["runs"], kept = clear_runs(runs.RUNS)
    done["archived"], _ = clear_runs(runs.ARCHIVE)
    done["kept"] = kept + len(live)
    for batch_id in batch.batch_ids():
        if batch_id not in live:
            shutil.rmtree(batch.BATCHES / batch_id)
            done["batches"] += 1
    logs = batch.BATCHES.parent / "logs"
    for path in logs.glob("*.jsonl") if logs.exists() else []:
        if path.stem not in live:
            path.unlink()
            done["logs"] += 1
    # a round only names its runs and batches, so it goes with them, unless one of its batches is going
    from play.game import round

    for rid in round.round_ids(round.ROUNDS):
        if not set(round.read(rid, round.ROUNDS)["batches"].values()) & live:
            shutil.rmtree(round.ROUNDS / rid)
            done["rounds"] += 1
    return done
