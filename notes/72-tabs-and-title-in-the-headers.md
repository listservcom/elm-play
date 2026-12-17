# 72 — the extract tabs, the sample name and the sub-view rows

Question: where do the extract tabs, the sample name and the sub-view rows belong, so that a long name does not move anything else?

Smallest change:
- The extract tool's tabs (graph, prompt, call, response) sit in the workspace header, after an empty title slot of fixed width (`--hdr-title`, 170px). The slot keeps the tabs at the same x whatever the name.
- The sample's name sits in the top bar's left side, in an absolutely positioned slot. It takes no room from the tabs or the controls, and long names are cut short.
- The sub-view rows (the graph row, the prompt row and the other tools' tab bars) use the header's indents (18px left, 10px right) at the sub height (34px), flush under the header.

What we saw: with a long name the top bar's tabs, the theme button and the workspace tabs keep their x positions. The sub-view rows are 34px with their content at the header's indents. Lint and tests pass.

Not done yet: the empty title slot leaves a gap before the workspace tabs. Drop it if the tabs should start at the left edge.
