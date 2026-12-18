"""Short texts to paste into a chat when looking at results: the numbers and the graph, without
image bytes, prompts' full text or other boilerplate.

    run_digest(run)          one run
"""

from pathlib import Path

from play import runs
from play.ask import applied_temperature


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
