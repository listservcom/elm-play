# 79 — run tabs in the workspace header; no empty bar

Question: transcribe's tabs (text, issues, prompt, call, response) sit in a bar under the header. Can they go into the header, and can the empty bar for read and compress go?

Smallest change:
- Transcribe's tabs move into the run header, as extract's already did. The header's title slot is dropped when there are tabs, so the tabs start at the left and the buttons on the right have room.
- The separate tab bar is removed. Read and compress have no tabs, so they no longer draw an empty bar.

What we saw: transcribe shows its five tabs in the header with the info, copy and clean buttons on the right, and the page has no errors.

Keep. Still to check: extract's tabs at their new left position.
