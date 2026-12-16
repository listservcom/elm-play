# 27: Stability across repeats

- Items are matched by content, because ids are made up fresh in every run.
  A node is its label (lowercased, spaces collapsed), or all its extra keys when it has no label. An edge is its two matched ends plus its label.
  A node with neither a label nor extras can only match itself, so it shows up as a one-off in each run.
- stable: the share of all distinct items seen that appeared in at least 80% of the runs. one-offs: items seen in exactly one run. Both need two or more runs.
- Each file row shows `stable % · one-offs` first. Click a row to open its combined graph below it, in json, drawn or panes (the same three buttons as a single run).
  Every item carries `seen: n/N` (in panes it sits at the right, orange when it is a one-off). In the drawing, items seen in fewer runs are fainter.
  Items are sorted most-seen first, with new ids (n1, e1) for the combined graph.
- Routes: `GET /api/stable/<batch>/<file>`. `GET /api/batches/<id>` now has stable and one-offs per file.
