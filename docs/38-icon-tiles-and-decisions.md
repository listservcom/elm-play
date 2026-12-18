# 38 · Icon tiles, decisions in the pane headers, and an issues tab

- Icons: the copy glyph was never defined, so copy buttons drew an empty square. It is now, along with
  rotate-ccw, scroll-text and up-from-line.
- Icon buttons share one style: a tile in every theme (its own light and dark colours), a soft change on hover
  and press, and three sizes from `ICON_SIZES` (s 22px for cards and pane headers, m 28px, l 40px). `iconButton`
  makes one.
- Each run records `transcribe_tries` (1 or 2) and `transcribe_from` (compressed or original). The transcribe
  text tab shows it in the Sent header, as "tries 1 · final compressed".
- The extract call tab shows the request only, with "text" or "image+text" in its header.
- The transcribe issues tab shows the whole text, with lines that have `[unclear` or a `?` lightly highlighted.
