"""A round in readable form: each graph as sentences, the answer key, the verdicts, a tally.

The report is written to work/rounds/<id>/report.md, for you or an agent to read. Sentences work
for any shape the model sends back, so the report does not change when the shape does.
"""

from pathlib import Path

from play import runs
from play.game import parts, round

POINTS = {"met": 10, "half": 5, "missed": 0}


def sentences(graph) -> list[dict]:
    """A graph as groups of sentences, one group per subject: [{subject, lines: [(predicate, object)]}].
    A node in no edge gets a group of its own with no lines."""
    label = {n.id: str(n.label if n.label is not None else n.id) for n in graph.nodes}
    groups: dict[str, list] = {}
    for e in graph.edges:
        subject = label.get(e.source, e.source)
        groups.setdefault(subject, []).append(
            (str(e.label or "→"), label.get(e.target, e.target))
        )
    linked = {x for e in graph.edges for x in (e.source, e.target)}
    for n in graph.nodes:
        if n.id not in linked:
            groups.setdefault(label[n.id], [])
    return [{"subject": s, "lines": lines} for s, lines in groups.items()]


def tally(round_id: str, rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> dict[str, dict]:
    """Per player: points, marks, turns judged, tokens and seconds, and points by service."""
    data = round.read(round_id, rounds)
    marks = round.verdicts(round_id, rounds)
    out = {p: {"points": 0, "met": 0, "half": 0, "missed": 0, "judged": 0, "turns": 0,
               "input_tokens": 0, "output_tokens": 0, "seconds": 0.0, "services": {}}
           for p in data["players"]}
    for t in round.turns(round_id, rounds):
        row = out[t["player"]]
        row["turns"] += 1
        row["input_tokens"] += t.get("input_tokens") or 0
        row["output_tokens"] += t.get("output_tokens") or 0
        row["seconds"] += t.get("seconds") or 0.0
        v = marks.get((t["player"], t["run"]))
        if not v:
            continue
        row["judged"] += 1
        for key, mark in v["needs"].items():
            row[mark] += 1
            row["points"] += POINTS[mark]
            service = key.split("/")[0]
            row["services"][service] = row["services"].get(service, 0) + POINTS[mark]
    return out


def write(round_id: str, rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> str:
    """Write the round's report.md and return its text."""
    data = round.read(round_id, rounds)
    g = parts.Game(name=data["game"], samples=data["samples"])
    try:
        g = parts.game(data["game"], games)
    except FileNotFoundError:
        pass  # the game was deleted: report what the round kept
    marks = round.verdicts(round_id, rounds)
    all_turns = round.turns(round_id, rounds)
    lines = [f"# Round {round_id}", "", f"Game: {data['game']}. {g.goal}", ""]

    lines += ["## Tally", "", "| player | points | met | half | missed | judged | tokens in / out | seconds |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for p, t in tally(round_id, rounds, games).items():
        lines.append(f"| {p} | {t['points']} | {t['met']} | {t['half']} | {t['missed']} | "
                     f"{t['judged']} of {t['turns']} | {t['input_tokens']} / {t['output_tokens']} | {t['seconds']:.1f} |")
    lines.append("")

    for sample in data["samples"]:
        needs = parts.needs_for(g, sample, games)
        lines += [f"## {sample}", "", "Answer key:", ""]
        lines += [f"- {s.name}/{n.id} ({n.level}): {n.ask} {a}" for s, n, a in needs] or ["- (none yet)"]
        lines.append("")
        for t in (t for t in all_turns if t["sample"] == sample):
            lines += [f"### {t['player']} · try {t['n']} · {t['run']}", ""]
            if t.get("running"):
                lines += ["Still running.", ""]
                continue
            if t.get("error"):
                lines += [f"Failed: {t['error']}", ""]
            try:
                graph = runs.graph_of(runs.find(t["run"]))
            except FileNotFoundError:
                graph = None
            for group in sentences(graph) if graph else []:
                if not group["lines"]:
                    lines.append(f"- {group['subject']}")
                for p, o in group["lines"]:
                    lines.append(f"- {group['subject']} · {p} · {o}")
            v = marks.get((t["player"], t["run"]))
            lines.append("")
            if v:
                lines.append(f"Verdict ({v['judge']}): " + ", ".join(f"{k} {m}" for k, m in v["needs"].items()))
                if v.get("note"):
                    lines.append(f"Note: {v['note']}")
            else:
                lines.append("Not judged yet.")
            lines.append("")

    text = "\n".join(lines)
    runs.save(rounds / Path(round_id).name / "report.md", text)
    return text
