# 87 — a run's errors and warnings are pinned in the right rail

Question: the extract error banner sits in the top of the workspace. Can the right rail hold a run's messages instead?

Smallest change:
- The error banner leaves the workspace header. The header's info button keeps a dot when the run failed, which points to the rail.
- The right rail's log opens with the run's messages pinned at its top: the run's error first, then its errors and warnings. The full log and its filters are below.
- A run that fails outside a step is logged as an error too, so it shows in the rail.

What we saw: the fixture run shows its warning and error pinned in the rail, the header has no banner, and the page has no errors.

Keep. Open: the rail doesn't open itself when a run fails; the dot is what points to it.
