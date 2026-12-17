# 85 — a set's batches move to the left rail

Question: the batch list at the top of the set's workspace grows with every run and takes the room. Can it move to the left rail?

Smallest change: the rail's second toggle is Sets / Batches in sets mode, the way Files / Runs works in samples mode. Batches lists the open set's batches, newest first. Picking one shows its samples in the workspace, which now holds only those samples.

What we saw: in the browser, the toggle lists the batch in the rail, picking it shows the two samples in the workspace, and the page has no errors.

Keep. Open: the rail's filter does not narrow the batch list yet.

## Filter (second part)

The rail's filter narrows the batch list by start time or by a sample's name. Checked in the browser: "bike" keeps the batch, "zzz" hides it; no errors.
