# 60 — swipe that moves on, and restore from the archive

Question: the swipe uncovered a background and dragged the whole way, and right swipe never worked. Can a row move the way Gmail's does, and can an archived item come back?

Smallest change:
- The colour is a shape that grows in the space the row leaves. It is inset 6px, its corners round as it grows (a square row ends as a circle), and its icon stays centred.
- A flick carries the row the rest of the way. A slow drag past a third of the row also finishes. A short move glides back.
- Archiving a run or a file drops a down arrow into the archive icon.
- Right swipe on an archived run or file restores it: a run goes back to the runs list, a file goes back to the samples list.

What we saw: the mid-drag shape is a pill with the icon centred. A short drag glides back and does nothing. An archive then restore round trip works through the page. Lint and tests pass.

Not yet: the flick speed and the drop arrow are tuned by eye. Test them on a real touch screen, and on a trackpad.
