# 09: Per-file runs, info popover, filter row

- The header keeps only the title. Run details (time, run id, cost, reuse, errors) open from an
  info icon as a popover, so the header height stays the same. A red dot shows a failed run.
- The files/runs toggle sits at the right of the filter box, which reads "filter" in both modes.
  Files mode filters file names; runs mode filters the selected file's runs.
- Runs mode shows only the selected file's runs. The step pane shows the run picked for that file,
  or the newest run when none is picked. Picking a run remembers it for that file.
- The selected file, the picked run for each file, the files/runs mode, and the info popover
  state all persist across reloads.
