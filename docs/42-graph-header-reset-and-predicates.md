# 42 — Graph header: reset, ids and labels, ctrl-drag rule, edge predicates

- Ids and labels are two separate toggles and can both be on or off. Both are remembered.
- A reset button clears the saved arrangement and lays the graph out again. Fresh layouts also get an overlap pass that pushes nodes apart until their dots and labels no longer overlap.
- Ctrl-drag on a node moves that node and the targets it points to, except targets that also point to some other node. A two-way link back to the selected node does not hold a target back.
- Edges read their predicate from `p` or `l`. When a predicate is there, it is the edge's label.
