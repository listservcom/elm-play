# 76 — a set's batch history

Question: can the sets workspace show the batches of a set, not just the latest run of each sample?

Smallest change: the workspace lists the set's batches, newest first (start time and sample count, or "running"). The picked batch (default newest) shows its samples in the table below. A new batch opens at once. Logs and the stable graph follow the batch in view.

What we saw: with a fixture set and one batch made from existing runs (kept in `work/`, which git ignores), the list shows the batch, the table shows both samples, and the page has no errors.

Keep. Still to do: a sample's link into its run, and queued/running/done/failed per sample.

## Sample status and run link (second part)

Each sample row in the batch shows a status word: queued, running, failed or done, worked out from its runs and the batch's planned count. A flat button opens the sample's last run in run view (read only). The status and the stats shrink first, so the name keeps its width.

What we saw: the fixture rows show "done" with names intact. The page has no errors.

Keep. Still to do: check queued, running and failed with real runs in progress.
