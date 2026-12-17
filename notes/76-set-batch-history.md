# 76 — a set's batch history

Question: can the sets workspace show the batches of a set, not just the latest run of each sample?

Smallest change: the workspace lists the set's batches, newest first (start time and sample count, or "running"). The picked batch (default newest) shows its samples in the table below. A new batch opens at once. Logs and the stable graph follow the batch in view.

What we saw: with a fixture set and one batch made from existing runs (kept in `work/`, which git ignores), the list shows the batch, the table shows both samples, and the page has no errors.

Keep. Still to do: a sample's link into its run, and queued/running/done/failed per sample.
