# 28: Batch log

- Every batch writes `work/logs/<batch id>.jsonl`, one JSON line per event: time, level (info, warn, error), file, repeat number, step, message.
  Events: batch started and done; each run started; each model call (tokens in and out, seconds); a warn for each problem in a graph
  (like an edge to a node that is not there); an error for a failed step; and a done line with the node and edge counts.
  A repeat that reused the text does not log a transcribe call.
- The scroll icon in the sets header opens the log under the view. It has a red dot when there is an error. It shows the events of the batches on screen, newest first.
- Filters: error, warn and info toggles, and a words box (every word must match the file, repeat, step or message, like `scan extract`). All remembered.
- Route: `GET /api/logs?ids=a,b`.
