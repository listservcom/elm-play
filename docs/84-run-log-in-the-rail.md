# 84 — every run keeps its own log, shown in the right rail

Question: samples mode has no log, because logs were only kept for batches. Can each run keep one, and can the log sit in the right rail for samples mode too?

Smallest change:
- Each run writes `log.jsonl` in its folder: run started, each step started, each failure, each problem as a warning, and run finished. Failures are errors.
- The run's info carries its log, newest first. The studio shows it in the right rail when the log toggle is on, in place of the step list.
- In sets mode the log still shows a set's batch events, as before.
- The rail's log rows put time and tool above the message, so long messages wrap instead of being cut off.

What we saw: a run with a fixture log shows its events in the right rail with the filters, and the step list hides while the log is open. Sets mode still works. Lint and tests pass, including a test that a run keeps its own log.

Keep. Open: log lines for a sample's run only (not yet for a batch's runs in the run view).
