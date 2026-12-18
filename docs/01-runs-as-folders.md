# Stage 1: runs as folders

**Question.** Can we look back at what we tried, and compare runs, without a database?

**Smallest change.** Every `play run` saves a folder in `work/runs/`, named by date, time and
sample: `2026-12-16-0412-bike`. Inside, one folder per step that ran, holding what went in and
what came out, plus `summary.json` to see the run at a glance. A failed run is saved too, with
`error.txt`.

**Try.**

    play run examples/bike.txt
    play run examples/bike.txt --reasoning high
    play run examples/bike.txt --addon only-these-keys
    play runs                     one line per run, newest first
    play runs high                only runs that mention "high"
    play show last --view full
    play delete last
    play delete --all             start fresh

Open a run folder and read `4-extract/prompt.md`, `call.json` and `graph.json`.

**Watch for.** Is everything you'd want to look at in the folder? Is anything there you never
open? Do the one-line summaries in `play runs` tell runs apart?

**Saw.** (fill in)

**Keep or undo.** (fill in)
