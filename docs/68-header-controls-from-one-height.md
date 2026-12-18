# 68 — top headers at 36px, controls sized from the same token

Question: the rail and workspace headers should share one height, and their buttons should fit inside it without pushing it up.

Smallest change:
- `--hdr-h` is 36px: the top header of each rail and of the workspace.
- `--hdr-ctl` is `--hdr-h` minus 8px (28px), so every header button keeps 4px clear above and below.
- `--hdr-glyph` is 16px, the glyph inside those buttons.
- The top bar is 42px (`--bar-h`), and its ellipsis fab sits centred in it.
- Detail headers and pane headers keep their own heights for now.

What we saw: both top headers measure 36px and every button in them is 28px and inside the header edges. Lint and tests pass.
