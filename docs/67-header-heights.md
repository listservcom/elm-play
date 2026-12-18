# 67 — one header height for the rails and the workspace

Question: the rail header and the workspace header were different heights, so their borders did not line up. Can one token set both?

Smallest change:
- `--hdr-h` (52px) is the height of every header in the run view: the rail's and the workspace's.
- The rail's filter icons moved into its header row, which holds the panel toggle on the left and the add, samples/runs, and archive icons on the right. The filter row is only the filter.
- Hidden archive icons keep their slots, so the icons beside them do not move.

What we saw: both headers are 52px and their borders line up. The icon positions hold when the archive icons show and hide. Lint and tests pass.

Not done yet: the detail headers in the workspace (tabs and controls) and the pane headers still use their own heights. They move onto the shared header next.
