"""A round in readable form: each graph as sentences, the answer key, every judge's verdicts, the scores.

The report is written to work/rounds/<id>/report.md, for you or an agent to read. Sentences work
for any shape the model sends back, so the report does not change when the shape does.
"""

from pathlib import Path

from play import runs
from play.game import parts, round, score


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


def write(round_id: str, rounds: Path = round.ROUNDS, games: Path = parts.GAMES) -> str:
    """Write the round's report.md and return its text."""
    data = round.read(round_id, rounds)
    g = parts.Game(name=data["game"], samples=data["samples"])
    try:
        g = parts.game(data["game"], games)
    except FileNotFoundError:
        pass  # the game was deleted: report what the round kept
    judges = round.judges(round_id, rounds)
    marks = {j: round.verdicts(round_id, j, rounds) for j in judges}
    all_turns = round.turns(round_id, rounds)
    lines = [f"# Round {round_id}", "", f"Game: {data['game']}. {g.goal}", ""]

    show = lambda x: "–" if x is None else x  # noqa: E731
    for j in judges or ["you"]:
        lines += [f"## Scores (judge: {j})", "",
                  "| player | score | insight | focus | steadiness | range | thrift | leash (words) | judged | tokens in / out | seconds |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for p, t in score.stats(round_id, j, rounds, games).items():
            lines.append(f"| {p} | {show(t['score'])} | {show(t['insight'])} | {show(t['focus'])} | {show(t['steadiness'])} | "
                         f"{show(t['range'])} | {show(t['thrift'])} | {show(t['leash'])} | {t['judged']} of {t['turns']} | "
                         f"{t['input_tokens']} / {t['output_tokens']} | {t['seconds']:.1f} |")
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
            lines.append("")
            found = [(j, marks[j].get((t["player"], t["run"]))) for j in judges]
            for j, v in found:
                if not v:
                    continue
                lines.append(f"Verdict ({j}): " + ", ".join(f"{k} {m}" for k, m in v["needs"].items()))
                if v.get("note"):
                    lines.append(f"Note: {v['note']}")
            if not any(v for _, v in found):
                lines.append("Not judged yet.")
            lines.append("")

    text = "\n".join(lines)
    runs.save(rounds / Path(round_id).name / "report.md", text)
    return text
