# Stage 2: a bare studio

**Question.** Is a graph easier to judge drawn than as JSON? What do we look at first?

**Smallest change.** `play studio` opens a page at http://127.0.0.1:8765 that only looks at runs:

- left: every run, newest first, with a filter box and × to delete. New runs from the command
  line show up by themselves.
- top: the run's settings, and a small red line if something failed (click it for the message).
- the four steps as boxes. Steps that didn't run are dashed. Click a step to see what it made.
- read: the original file beside the text sent on.
- extract: the graph drawn beside its JSON (compact or full), then tabs for the exact prompt
  and the whole call. Problems and extras sit above the graph.

Each node is drawn with its id, then anything extra the model added. The drawing comes from
cytoscape on a CDN, so it needs internet; the JSON shows without it.

**Try.** Keep `play studio` open in one terminal. In another, make runs that differ by one
setting, and flip between them.

**Watch for.** What do you click first? What do you wish you could click that does nothing?
That's the next stage.

**Saw.** (fill in)

**Keep or undo.** (fill in)
