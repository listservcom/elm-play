# 73 — the design view

Question: the run view shows what ran. Where do the prompts and settings get changed, and how is that laid out?

Smallest change, in three parts that mirror the run view:
- Left rail: the four tools (read, compress, transcribe, extract), each with its settings summary. Choosing one opens it in the workspace. The rail collapses like the others.
- Workspace: the header holds the tool's name and, for transcribe and extract, the tabs `prompt | config`. The prompt tab is the existing base | add-on | full row with its controls. The config tab is the tool's settings, shared with the old editor.
- Right rail: the notes of the base or add-on in view, then the runs that used the selected variant (from what each run recorded). The notes button in the prompt row is gone here, since the rail is always there.

Also in this commit:
- Prompt functions (save, revert, leaving to save, the page-hide save) use the design view's tool when that view is open.
- The top bar's Design and Run tabs redraw the whole view.
- The gear is gone from the step cards. The rail toggles are narrower, the sub-view tabs use one style with a teal line on the bar's bottom border, and primary text is a little lighter.
- Left rail order: batch, run, add.
- Node menu: while neighbours are highlighted, only Unfocus is offered.

What we saw: the design view shows the four tools, the prompt and config tabs, and the right rail's notes and usage. The prompt row fills the workspace (290 to 810). No page errors. Lint and tests pass.

Not done yet: the run view is not read-only yet (its prompt view and settings still read as editable), and the editor code path that the removed gear used is still in the code.
