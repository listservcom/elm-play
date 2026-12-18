# 64 — prompt header, tab-aware controls and notes icon

Question: the prompt editor mixed the tabs, the variant name, the notes and a bottom bar for new variants. Can the header and the content be simpler?

Smallest change:
- The detail bar has the tabs on the left (base | add-on | full) and the controls on the right. The controls depend on the tab. On base and add-on: clone, delete, revert, save, and notes. On full: no controls.
- The notes toggle uses lucide notebook-pen. The pencil icon is kept for edit.
- The variant text sits directly under the chips, with no section title.
- The notes rail lists the variants of the part in view. Each row has the variant's name (rename) and its notes.
- The bottom new-variant bar is gone. A new variant comes from clone, then rename in the notes rail.

What we saw: the header shows the tabs and controls, the notes icon is shown only on base and add-on, the text sits under the chips, and the rail lists the current part's variants. Lint and tests pass.
