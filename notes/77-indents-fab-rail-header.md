# 77 — indents, the fab's slot, and the run rail header

Question: can the edges sit closer, the top bar's fab move clear of the right rail toggle, and the run rail's three controls sit at the right?

Smallest change:
- Shared indents drop about 25%: `--in` 24→18px, `--indent-l` 18→14px, `--indent-r` 10→8px.
- The fab moves to the slot left of the theme button (`--fab-gap` 36px from the right edge). The top bar no longer reserves room for it on the right.
- The run rail's archive slots come before the trio, so the trio (view, file/list, add) sits at the right edge. The archive slots keep their room while hidden, as before.

What we saw: the fab sits 4px clear of the rail toggle; the trio's right edge matches the rail's content edge.

Keep. Open: the issues tab on transcribe flags any line with a question mark, while the retry count only counts question marks inside words or numbers.
