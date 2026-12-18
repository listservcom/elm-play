# 71 — the steps and the selected detail move to the right rail

Question: the cards and the selected node's detail sat in a split above the workspace. Can they move to the right rail, with the steps on top and the detail below? Then the workspace header only needs to say where we are.

Smallest change:
- The right rail shows the four step cards in order (the full cards, with their settings and play and gear buttons), then the detail of the selected node or edge.
- The split above the workspace is gone, so the workspace shows only its tabs and its pane.
- The workspace header's title is 14px, so it says which sample we are on without competing with the controls.
- The rail's clicks use the same handler as the workspace, so a card click selects that tool.
- The graph's header row no longer reaches past the workspace edges. Its negative margin only applies to the prompt editor now.
- A click in the workspace was being read as a viewer link, because the body carries a `data-view` attribute for the top bar. The viewer check now ignores the body.

What we saw: four cards show in the rail, a card click selects that tool, a selected node's detail shows below the cards, and the graph header sits inside the workspace (290 to 810). The header tests still pass with no page errors. Lint and tests pass.

Not done yet: the workspace header has room for more controls; that is the next decision.
