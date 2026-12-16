# 25: Sets and batches (backend)

- A set is a named list of sample names: `work/sets/<name>.json`.
- A batch runs a set several times: `work/batches/<id>/batch.json` lists the runs it made. The runs are ordinary runs in `work/runs/`.
- Run 1 of each file is the full pipeline. The other repeats start from extract and reuse run 1's pages and text.
  `repeat_from: "read"` runs every repeat in full instead. If run 1 leaves nothing to reuse, the other repeats are skipped and counted.
- A small worker pool (1 to 4 at a time) runs the jobs. Repeats are 1 to 20.
- New run folders are claimed with `mkdir`, so parallel runs never share a folder.
- Routes: `GET/POST/DELETE /api/sets[/name]`, `GET/POST /api/batches`, `GET /api/batches/<id>`.
  A batch can be started with `files` in the body to run one file.
