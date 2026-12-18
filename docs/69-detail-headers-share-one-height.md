# 69 — detail, pane and notes headers share one height

Question: the detail headers (tabs, graph and prompt headers), the pane headers and the notes rail header used three different heights (42, 32 and 34px). Can they share one?

Smallest change:
- `--sub-h` is 34px, the height of every detail header, pane header and the notes rail's header. It replaces `--head-h`.
- `--sub-ctl` is `--sub-h` minus 8px (26px), the size of the buttons in those headers.
- The top headers keep `--hdr-h` (36px) and their own buttons.

What we saw: the detail header measures 34px, its buttons 26px. Lint and tests pass.
