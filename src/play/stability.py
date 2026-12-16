"""What holds still across repeated runs of one file.

Node ids (n1, n2) are made up fresh in every run, so items are matched by content instead:

    a node is its label (lowercased, spaces collapsed), or all of its extra keys if it has no label
    an edge is its two matched ends plus its label (or extras)

An item that cannot be matched (no label and no extras) only matches itself. An edge whose end is not
a node keeps that end as written. Each item counts at most once per run.

stable    the share of all the distinct items seen that turned up in at least 80% of the runs
one-offs  how many items turned up in only one run
Both need at least two runs.
"""

import json
import math

from play.graph import Graph

STABLE_AT = 0.8


def norm(text: str) -> str:
    return " ".join(text.lower().split())


def identity(item: dict, skip: set[str]) -> str | None:
    label = item.get("label")
    if isinstance(label, str) and label.strip():
        return norm(label)
    rest = {k: v for k, v in item.items() if k not in skip}
    return norm(json.dumps(rest, sort_keys=True)) if rest else None


def combine(graphs: list[Graph]) -> dict:
    """The graphs of several runs as one: every distinct item, and in how many runs it was seen."""
    runs = len(graphs)
    nodes: dict[str, dict] = {}
    edges: dict[tuple, dict] = {}
    for i, g in enumerate(graphs):
        keys: dict[str, str] = {}
        seen_nodes: set[str] = set()
        for node in g.nodes:
            d = node.model_dump()
            key = identity(d, {"id"}) or f"?{i}:{d['id']}"
            keys[d["id"]] = key
            if key not in seen_nodes:
                seen_nodes.add(key)
                nodes.setdefault(key, {"first": d, "count": 0})["count"] += 1
        seen_edges: set[tuple] = set()
        for edge in g.edges:
            d = edge.model_dump()
            ends = (keys.get(d["source"], d["source"]), keys.get(d["target"], d["target"]))
            key = (*ends, identity(d, {"id", "source", "target"}) or "")
            if key not in seen_edges:
                seen_edges.add(key)
                edges.setdefault(key, {"first": d, "count": 0, "ends": ends})["count"] += 1

    by_count = sorted(
        nodes.items(), key=lambda kv: -kv[1]["count"]
    )  # stable sort keeps first-seen order
    union_id = {key: f"n{n}" for n, (key, _) in enumerate(by_count, 1)}
    seen = lambda c: f"{c}/{runs}"  # noqa: E731
    out_nodes = []
    for key, entry in by_count:
        d = {k: v for k, v in entry["first"].items() if k != "id"}
        out_nodes.append({"id": union_id[key], **d, "seen": seen(entry["count"])})
    out_edges = []
    for n, (_, entry) in enumerate(sorted(edges.items(), key=lambda kv: -kv[1]["count"]), 1):
        d = {k: v for k, v in entry["first"].items() if k not in ("id", "source", "target")}
        s, t = (union_id.get(end, end) for end in entry["ends"])
        out_edges.append(
            {"id": f"e{n}", "source": s, "target": t, **d, "seen": seen(entry["count"])}
        )

    counts = [e["count"] for e in nodes.values()] + [e["count"] for e in edges.values()]
    stable = oneoffs = None
    if runs >= 2 and counts:
        need = math.ceil(STABLE_AT * runs)
        stable = round(100 * sum(c >= need for c in counts) / len(counts))
        oneoffs = sum(c == 1 for c in counts)

    def short(item: dict) -> dict:
        keys = {"label": "l", "source": "s", "target": "t"}
        return {keys.get(k, k): v for k, v in item.items()}

    compact_nodes = [short(n) for n in out_nodes]
    compact_edges = [short(e) for e in out_edges]
    return {
        "runs": runs,
        "stable": stable,
        "oneoffs": oneoffs,
        "full": {"nodes": out_nodes, "edges": out_edges},
        "compact": {"nodes": compact_nodes, "edges": compact_edges},
    }
