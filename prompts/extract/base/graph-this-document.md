Graph this document.

A graph has nodes and edges. An edge connects two nodes.

Answer with one JSON object and nothing else, in this shape:

{
  "nodes": [{"id": "n1"}, {"id": "n2"}],
  "edges": [{"id": "e1", "s": "n1", "t": "n2"}]
}

- Node ids are n1, n2, n3, ... and edge ids are e1, e2, e3, ...
- "s" is the node an edge starts from, and "t" the node it goes to.
