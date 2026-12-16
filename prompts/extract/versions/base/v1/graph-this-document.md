Graph this document.

A graph has nodes and edges. An edge connects two nodes.

Answer with one JSON object and nothing else, in this shape:

{
  "nodes": [{"id": "n1", "l": "short label"}, {"id": "n2", "l": "short label"}],
  "edges": [{"id": "e1", "s": "n1", "t": "n2", "l": "short label"}]
}

- Node ids are n1, n2, n3, ... and edge ids are e1, e2, e3, ...
- "s" is the node an edge starts from, and "t" the node it goes to.
- "l" is a short label: the name of a node, or what an edge says about how its two nodes relate.
