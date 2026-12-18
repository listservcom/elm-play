# 41 — Graph click, drag and layout

- Single click on a node or edge only updates the header and marks the item orange. The drawing does not change.
- Cause of the drawing changing on click: the drawn graph container carried `data-ids` and `data-focus`, which the ids/labels and focus button selectors also matched, so every click on the canvas flipped those settings. The container attributes are now `data-mode-ids` and `data-mode-focus`.
- A tap right after a ctrl-drag is ignored.
- Ctrl-drag moves a node together with its neighbours.
- Layout is saved and reused after reload, and across ids/labels and focus switches.
- Debug logging removed.
