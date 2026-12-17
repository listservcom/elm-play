"""Short texts to paste into a chat when looking at results: the numbers and the graph, without
image bytes, prompts' full text or other boilerplate.

    run_digest(run)          one run
    file_digest(batch, file) one file in a batch: its repeats, what held still, the combined graph
    set_digest(...)          every file of a set, shorter
"""

import json
import math
from collections import Counter
from pathlib import Path

from play import batch, runs, stability
from play.ask import applied_temperature

UNSTABLE_SHOWN = 20


def tok(n: int) -> str:
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def span(xs: list[int]) -> str:
    if not xs:
        return "–"
    lo, hi = min(xs), max(xs)
    return str(lo) if lo == hi else f"{lo}–{hi}"


def counted(items: list[str], of: int) -> str:
    return " · ".join(f"{text} ({n} of {of})" for text, n in Counter(items).most_common())


def prompt_line(settings: dict, used: dict | None, steps: set[str]) -> str:
    out = []
    for tool in ("transcribe", "extract"):
        if tool not in steps:  # a text file has no transcribe tool, so its prompt is not news
            continue
        s = settings[tool]
        rec = (used or {}).get(tool) or {}
        base_ref = rec.get("base") or {}
        base = s["base"] + (f" [{base_ref['id']}]" if base_ref.get("id") else "")
        add = rec.get("addon")
        adds = [f"{add['name']} [{add['id']}]"] if add else ([s["addon"]] if s.get("addon") else [])
        out.append(f"{tool}: {' + '.join([base, *adds])}")
    return " · ".join(out)


def label_of(item: dict) -> str:
    label = item.get("label")
    if isinstance(label, str) and label:
        return label
    rest = {k: v for k, v in item.items() if k not in ("id", "seen")}
    return json.dumps(rest, ensure_ascii=False) if rest else item["id"]


def unstable(union: dict) -> list[str]:
    need = math.ceil(stability.STABLE_AT * union["runs"])
    names = {n["id"]: label_of(n) for n in union["full"]["nodes"]}
    found = []
    for n in union["full"]["nodes"]:
        if int(n["seen"].split("/")[0]) < need:
            found.append(f'"{label_of(n)}" {n["seen"]}')
    for e in union["full"]["edges"]:
        if int(e["seen"].split("/")[0]) < need:
            arrow = f"{names.get(e['source'], e['source'])} → {names.get(e['target'], e['target'])}"
            found.append(f"{arrow}{' (' + e['label'] + ')' if e.get('label') else ''} {e['seen']}")
    return found


def graph_lines(graph: dict) -> list[str]:
    lines = ["nodes:", *(f"  {json.dumps(n, ensure_ascii=False)}" for n in graph["nodes"])]
    return lines + ["edges:", *(f"  {json.dumps(e, ensure_ascii=False)}" for e in graph["edges"])]


def file_digest(
    batch_id: str,
    file: str,
    batches: Path | None = None,
    graph: bool = True,
    shown: int = UNSTABLE_SHOWN,
) -> str:
    data = batch.read_batch(batch_id, batches)
    info = batch.info(batch_id, batches)
    entry = info["files"][file]
    made = entry["runs"]
    done = [r for r in made if not r["running"]]
    s = data["settings"]
    again = "extract repeated" if data["repeat_from"] == "extract" else "each run in full"
    steps = {x for r in made for x in r["steps"]}
    e = s["extract"]
    temp = applied_temperature(e["model"], e["reasoning"], e.get("temperature"))
    model = f"{e['model']} · {e['reasoning']}" + (f" · temp {temp}" if temp is not None else "")
    head = [file, model, f"{len(done)} runs ({again})"]
    lines = [" · ".join(head)]
    if "transcribe" in steps:
        t = s["transcribe"]
        lines.append(
            f"transcribe {t['model']} · {t['reasoning']} · compress {s['compress']['longest_side']} px, {s['compress']['compression']}%"
        )
    lines.append("prompts: " + prompt_line(s, data.get("prompts_used"), steps | {"extract"}))
    tin = sum(r["input_tokens"] for r in made)
    tout = sum(r["output_tokens"] for r in made)
    seconds = round(sum(r["seconds"] for r in made))
    held = (
        f" · stable {entry['stable']}% · one-offs {entry['oneoffs']}"
        if entry["stable"] is not None
        else ""
    )
    lines.append(f"tokens {tok(tin + tout)} ({tok(tin)} in / {tok(tout)} out) · {seconds} s{held}")
    good = [r for r in done if not r["error"] and r["nodes"] is not None]
    lines.append(
        f"nodes {span([r['nodes'] for r in good])} · edges {span([r['edges'] for r in good])}"
    )
    problems = counted([p for r in done for p in r["problems"]], len(done))
    if problems:
        lines.append("problems: " + problems)
    errors = counted([r["error"].splitlines()[0] for r in done if r["error"]], len(done))
    if errors:
        lines.append("errors: " + errors)
    if entry["skipped"]:
        lines.append(f"{entry['skipped']} repeats skipped: the first run left nothing to reuse")
    running = len(made) - len(done) + max(0, entry["planned"] - len(made))
    if running:
        lines.append(f"{running} runs not finished yet")
    union = stability.combine(batch.graphs_of([r["run"] for r in done]))
    if union["runs"] >= 2:
        loose = unstable(union)
        if loose:
            more = f" · +{len(loose) - shown} more" if len(loose) > shown else ""
            lines.append("unstable: " + " · ".join(loose[:shown]) + more)
    if graph and union["runs"]:
        lines.append("combined graph (compact; seen = runs it appeared in):")
        lines += graph_lines(union["compact"])
    if done:
        try:
            lines += source_lines(runs.find(done[0]["run"]))
        except FileNotFoundError:
            pass  # the run was moved or removed: the digest still has the results
    return "\n".join(lines)


def set_digest(set_name: str, files: list[str], batches: Path | None = None) -> str:
    lines = [f"set: {set_name} · {len(files)} files"]
    for file in files:
        batch_id = batch.latest(file, batches)
        if batch_id is None:
            lines.append(f"\n{file} · not run yet")
        else:
            lines.append("\n" + file_digest(batch_id, file, batches, graph=False, shown=5))
    ids = sorted({b for f in files if (b := batch.latest(f, batches))})
    events = batch.read_log(ids, batches)
    bad = Counter(e["level"] for e in events if e["level"] in ("error", "warn"))
    if bad:
        lines.append(f"\nlog: {bad['error']} errors · {bad['warn']} warnings")
    return "\n".join(lines)


def source_lines(folder: Path) -> list[str]:
    """The source, so the results can be checked against it: a text sample as it was, or for an
    image or PDF the transcription (the image itself does not go in text)."""
    read_dir = folder / runs.FOLDERS["read"]
    originals = sorted(read_dir.glob("original.*")) if read_dir.exists() else []
    text_file = next((o for o in originals if o.suffix in (".txt", ".md")), None)
    if text_file:
        return ["original text:", text_file.read_text().rstrip()]
    # a PDF with its own text is read without transcription: the text then comes from the read tool
    spoken, label = folder / runs.FOLDERS["transcribe"] / "text.txt", "transcription"
    if not spoken.exists():
        spoken, label = folder / runs.FOLDERS["read"] / "text.txt", "text read from the file"
    lines = [f"original: {originals[0].name if originals else 'none'} ({label} below)"]
    if spoken.exists():
        lines += [f"{label}:", spoken.read_text().rstrip()]
    return lines


def run_digest(name: str) -> str:
    folder = runs.find(name)
    s = runs.Summary.model_validate_json((folder / "summary.json").read_text())
    c = s.settings
    x = c.extract
    temp = applied_temperature(x.model, x.reasoning, x.temperature)
    model = f"{x.model} · {x.reasoning}" + (f" · temp {temp}" if temp is not None else "")
    lines = [f"{s.run} · {Path(s.sample).name} · {model}"]
    steps = ", ".join(x + (" (reused)" if x in s.reused else "") for x in s.steps)
    lines.append(f"steps: {steps}")
    lines.append(
        f"tokens {s.input_tokens} in / {s.output_tokens} out · {s.seconds} s"
        f" · nodes {s.nodes if s.nodes is not None else '–'} · edges {s.edges if s.edges is not None else '–'}"
    )
    lines.append(
        "prompts: "
        + prompt_line(c.model_dump(), None, set(s.steps) | {"extract"})
        + (f" · images {c.extract.images}" if s.pages else "")
    )
    if s.problems:
        lines.append("problems: " + " · ".join(s.problems))
    if s.error:
        lines.append("error: " + s.error.splitlines()[0])
    graph = folder / runs.FOLDERS["extract"] / "graph.json"
    if graph.exists():
        lines.append("graph (compact):")
        lines.append(graph.read_text().rstrip())
    lines += source_lines(folder)
    return "\n".join(lines)
