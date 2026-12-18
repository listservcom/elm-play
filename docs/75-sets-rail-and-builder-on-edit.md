# 75 — the sets rail lists the sets; the builder opens only to edit

Question: the sets rail was always the file-and-set builder, which is wide and is in the way most of the time. Can the rail show the sets, and the builder open only when a set is being made or edited?

Smallest change:
- In sets mode the rail lists the sets, each with its number of samples. Choosing one opens it in the workspace, as before.
- The builder (samples on one side, the set's samples on the other) opens when a new set is made, or when the set's edit button in the workspace header is pressed. A done button closes it, and the rail goes back to the list.
- The builder's rail is 480px wide. The list is the usual 290px.
- The sets header keeps its controls on one line. The reasoning chips move into its gear popup, so the header's buttons do not overlap.

What we saw: the list shows the sets, a new set opens the builder and widens the rail, done closes it, and the edit button toggles it. No page errors. Lint and tests pass.

Not done yet: the workspace still shows the set's members and runs as before. The batch view and the logs are the next stages.
