# 40 · Ids only and highlight neighbours in the drawing

Two buttons sit at the right of the graph header, in the drawn view only (the slots are kept in the other views,
so nothing moves):

- **ids only** (`#`): labels on the drawing show each node's id and each edge's id.
- **highlight neighbours** (target): with a node or edge selected, everything except it and its neighbours
  is faded. Selecting something else moves the highlight without redrawing the layout.

Both switches are remembered. Turning one on or off redraws the drawing; the layout is random, as before.
