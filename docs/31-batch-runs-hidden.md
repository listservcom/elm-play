# 31 · Batch runs stay out of the way

Each run made by a batch now records `batch` (the batch id) in its summary. In work mode those runs are left
out of the runs list and the per-file run counts, so fiddling with prompts isn't buried under repeats. A batch
run still shows when it is the run picked for its file (opening one from sets mode picks it). Sweep removes
them as before.
