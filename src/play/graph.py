"""The graph: nodes, and edges that connect them.

In code we use clear names (source, target, label). The model writes short keys (s, t, l) to save tokens.
Both are accepted when reading. When showing a graph, "compact" uses the short keys and
"full" uses the clear names.

Anything the model adds beyond this shape is kept, not thrown away. Those extras are how we
find out what the shape is missing.
"""

import json
import re
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_serializer

SHAPE = ConfigDict(validate_by_name=True, validate_by_alias=True, extra="allow")


class _Labelled(BaseModel):
    """A node or edge with an optional label. It is left out of the output when there is none."""

    @model_serializer(mode="wrap")
    def _without_empty_label(self, handler):
        data = handler(self)
        for key in ("label", "l"):
            if key in data and data[key] is None:
                del data[key]
        return data


class Node(_Labelled):
    model_config = SHAPE
    id: str
    label: Any = Field(default=None, alias="l")


class Edge(_Labelled):
    model_config = SHAPE
    id: str
    source: str = Field(alias="s")
    target: str = Field(alias="t")
    # the predicate: written as p in some prompts, as l in others; both are read, and the drawing shows it
    label: Any = Field(default=None, alias="l", validation_alias=AliasChoices("l", "p", "label"))


class Graph(BaseModel):
    model_config = SHAPE
    nodes: list[Node] = []
    edges: list[Edge] = []

    def problems(self) -> list[str]:
        """Things that look wrong, in plain words. A graph with problems is still shown."""
        ids = [n.id for n in self.nodes]
        found = []
        for dup in sorted({i for i in ids if ids.count(i) > 1}):
            found.append(f"node id {dup} is used more than once")
        for e in self.edges:
            for end, node in (("source", e.source), ("target", e.target)):
                if node not in ids:
                    found.append(f"edge {e.id}: its {end} {node} is not a node")
        return found

    def extras(self) -> list[str]:
        """Keys the model added that our shape doesn't have, like 'nodes[].label'."""
        keys = {k for k in self.model_extra or {}}
        keys |= {f"nodes[].{k}" for n in self.nodes for k in n.model_extra or {}}
        keys |= {f"edges[].{k}" for e in self.edges for k in e.model_extra or {}}
        return sorted(keys)

    def show(self, view: str = "compact") -> str:
        """The graph as JSON, one node or edge per line. view is 'compact' or 'full'."""
        data = self.model_dump(by_alias=(view == "compact"))
        out = ["{"]
        keys = list(data)
        for i, key in enumerate(keys):
            value = data[key]
            comma = "," if i < len(keys) - 1 else ""
            if isinstance(value, list) and value:
                rows = [f"    {json.dumps(v, ensure_ascii=False)}" for v in value]
                out.append(f'  "{key}": [\n' + ",\n".join(rows) + f"\n  ]{comma}")
            else:
                out.append(f'  "{key}": {json.dumps(value, ensure_ascii=False)}{comma}')
        out.append("}")
        return "\n".join(out)


def read_graph(answer: str) -> Graph:
    """The graph in a model's answer. Tolerates a ```json fence around it."""
    text = answer.strip()
    fenced = re.match(r"^```[a-zA-Z]*\s*(.*?)\s*```$", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    return Graph.model_validate(json.loads(text))
