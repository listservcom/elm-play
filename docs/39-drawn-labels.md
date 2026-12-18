# 39 · Shorter labels in the drawing, with a full-label hover

- Labels in the drawn graph are cut to 24 characters with an ellipsis (`LABEL_MAX` in the script).
  Nodes show their label (or id when there is none); edges show their label.
- Hovering a node or edge shows its full caption in a small note above it: 11px, see-through, no border or
  shadow, so it doesn't read as a sticker. The caption follows the compact/full choice.
