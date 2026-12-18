# play: the backend

`play` turns a sample (a text, a photo, a scanned PDF) into a graph of nodes and edges, in four steps,
and keeps a record of every attempt. This guide is for someone reading the code. For the UI, see
[studio.md](studio.md); for the rules we follow, see [play-policies.md](play-policies.md); for the words,
see [names.md](names.md).

## The pipeline

A run takes one sample through the four tools in order. Each tool reads what the one before it saved.

1. **read** (`tools/read.py`): a text file becomes text; an image becomes one page; a PDF becomes its
   text if it has a text layer, and one page per sheet if it is a scan.
2. **compress** (`tools/compress.py`): pages are turned upright and scaled down to the chosen size, so
   they cost less to send. A picture is never made bigger, and a picture that gains nothing is kept as
   it was.
3. **transcribe** (`tools/transcribe.py`): pages are sent to a model, which reads them and answers in
   plain text. An unclear mark is either re-read at the original size (a setting) or kept as it is.
4. **extract** (`tools/extract.py`): the text is sent to a model with the base prompt and any add-on.
   The model answers in JSON, using the graph's short keys (`s`, `t`, `l`), which we read back into the
   clear names in `graph.py` (`source`, `target`, `label`).

Each tool has a settings section (`settings.py`) and a prompt (`prompts.py`). A tool can be started from
any earlier run's output: the steps before it are copied, and only the rest runs again.

## Modules

| Module | What it does |
| --- | --- |
| `cli.py` | The command line: `play run`, `play runs`, `play show`, `play delete`, `play studio`, `play round`, `play judge`, `play report`. |
| `runs.py` | One run: the folder, its steps, its summary, its log. Also the archive. |
| `batch.py` | Batches: running some samples several times, with a limit on model calls. A round plays one per player. |
| `stability.py` | Compares repeated runs of one sample: which nodes and edges hold still. |
| `prompts.py` | Named sections for each tool, each with variants (one prompt text each), and the versions a run used. |
| `settings.py` | The settings for each tool, and how they are stored. |
| `graph.py` | Nodes and edges, the short and clear key names, and the checks that find problems. |
| `pages.py` | A sample's pages: one per image, one per sheet of a scanned PDF. |
| `digest.py` | A short text summary of a run, for pasting into a chat without image bytes. |
| `sweep.py` | Clears runs, the archive, batches, logs and rounds. It keeps samples, prompts and games. |
| `ask/` | Sends a question to a model and returns the answer. `ask/__init__.py` picks the company from the model's name, and `anthropic.py` and `openai.py` each do the sending. |
| `game/parts.py` | The parts of a game, as files in `games/`: games, services, players, answer keys. |
| `game/round.py` | A round: one batch per player, the turns, the verdicts, stopping, and which players have played. |
| `game/report.py` | A round in readable form: graphs as sentences, every judge's verdicts and scores, `report.md`. |
| `game/judge.py` | A model judge: asks it about each turn, in the background, and saves its verdicts. |
| `game/score.py` | The tally, the stats, the levels and the score of each player, by one judge; and a game's leaderboard. |
| `game/learned.py` | Findings: noticed in a judge's verdicts across a game's rounds, kept in `games/learned.md`, promoted into an extract add-on and a next player. |
| `studio/server.py` | The local web server for the studio, with its JSON routes. |
| `studio/play_api.py` | The play view's routes, under `/api/play/`. |
| `studio/page.html`, `studio/ui/`, `studio/views/` | The page the studio serves. See [studio.md](studio.md). |

## Where things are kept

Everything a run makes goes under `work/`, which git ignores. Delete it to start fresh.

| Path | What it is |
| --- | --- |
| `work/runs/<name>/` | One run: a folder named by date, time and sample (`2026-12-16-0412-receipt`). |
| `work/runs/<name>/summary.json` | The run at a glance: its settings, counts, problems, any error, the prompt versions it used, and whether it is still running. |
| `work/runs/<name>/log.jsonl` | The run's events, one per line: started, each step started, each failure, each problem, finished. |
| `work/runs/<name>/<step>/` | What each tool took in and gave out, in its own folder. |
| `work/archive/` | Runs taken off the list. They wait here until restored or deleted for good. |
| `work/samples/` | Files added in the studio. |
| `work/archived-samples/` | Files taken off the list, with no run to show. |
| `work/batches/<id>/batch.json` | A batch: its set, its start, its settings, its samples and their runs. |
| `work/logs/<id>.jsonl` | A batch's log: the events of the whole batch. |
| `work/rounds/<id>/` | A round: `round.json` (the game, the players as they played, a batch each), `verdicts/<judge>/<player>/<run>.json`, and `report.md`. |
| `games/` | The games, services, players, answer keys and kept findings. In the repo, not in `work/`: see [game.md](game.md). |
| `prompts/<tool>/<section>/` | The prompt sections, the variants, and the index of each (`index.json`, then one `.md` per variant). Local and git-ignored: the repo ships without them, so your own folder is never overwritten by a pull. |

A run's name is its date, time and sample name, so runs sort by time. If the name is taken, it gets `-2`,
`-3` and so on.

## A run

`runs.run_sample` does one run. Its steps are:

1. Make the run's folder and write its settings and a first summary, with `running` set.
2. Write a "run started" event to the log.
3. Run each tool in order. Each tool's start is logged; each failure is logged as an error and sets the
   summary's error. Each problem a tool reports is logged as a warning.
4. Save the summary after each tool, so the studio can show progress.
5. Clear `running`, log "run finished", and save.

Anything unexpected in a tool becomes the run's error, not a crash: the run is still saved, and the
studio shows it.

The studio reads a run through `/api/runs/<name>`, which returns the summary, each tool's output, and the
run's log, newest first. The page refreshes on a timer, and it redraws only the parts whose content changed.

## Batches

A **batch** runs some samples with the same settings, each a number of times (the repeats), and keeps
its history in `work/batches/`. A round of a game plays one batch per player; the studio starts
batches only through rounds.

`batch.start` writes the batch and starts `batch.work` in a background thread. `batch.work`:

- runs the local steps (read and compress) for all samples together, in a pool of eight threads, since
  they cost nothing;
- sends model calls through one gate, which lets a set number of them run at once (the parallel
  setting, 1 to 4), across every sample in the batch;
- queues the calls in sample order. With five samples and two in parallel: sample 1 takes calls 1 and 2,
  then samples 3 and 4, then sample 5 and sample 2's first call, and so on;
- lets extract wait for its own transcribe calls inside its sample;
- marks a sample failed when one of its calls fails, and carries on with the rest;
- writes a log event for each call's start and end, and each problem.

A failed sample can be run again as a new batch. The history stays.

`batch.info` reads a batch's state for the studio: each sample's runs, whether each is running or failed,
its steps, nodes, edges, problems, tokens and seconds, and how many runs were planned (the repeats less
those that were skipped).

## Stability

`stability.py` compares the runs of one sample. Node ids (`n1`, `n2`) are made up fresh in every run, so
items are matched by content: a node is its label, lowercased with spaces collapsed, or all its extra
keys if it has no label; an edge is its two matched ends and its label.

- **stable**: the share of all distinct items that appeared in at least 80% of the runs.
- **one-offs**: items seen in exactly one run.

Both need two or more runs.

## Prompts

Each tool's prompt is a **base** (the stable part) plus an optional **add-on** (one small piece chosen
per run). Each part is a section, holding variants. A variant has a stable id (`v_` plus hex) that
survives renaming, and references use the id.

No prompt name is fixed in the code. Settings that name no base use the oldest base in
`prompts/<tool>/base/`, so the studio and the CLI work with whatever prompts your folder holds. In the
studio, a remembered base or add-on that is no longer there falls back the same way. A game's player
can name a base or leave it out; a round refuses to start if a named one is gone, and `round.json` keeps
the one each player used.

A run records the variant id and name of each part it sent (`prompts_used` in the summary) and the
version of each part (`prompt_versions`). The run view shows what was sent, using those records. The
design view is the only place a prompt is edited, and a save writes the version every later run uses.
Removing a variant moves its file to `_archive`, where it is not read.

## Models

`ask.ask(model, instructions, text, reasoning, pages, json)` is the one function every tool calls. The
model's name picks the company: names that start with `claude` go to Anthropic (Messages API); the rest
go to OpenAI (Responses API). Keys come from the environment: `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`.
Keys are never written to a file or printed.

Reasoning is a setting (none, low, medium, high) and is sent with each call.

## The studio server

`studio/server.py` uses the standard library's `ThreadingHTTPServer`, on `127.0.0.1:8765`. There is no
framework and no database. It serves the page at `/`, the files under `/ui/` and `/views/`, and a JSON API:

| Routes | What they do |
| --- | --- |
| `GET /api/status`, `/api/runs`, `/api/runs/<name>`, `/api/archive`, `/api/archived-samples` | The state of the runs and the lists. |
| `GET /api/digest?run=<name>` | A run's digest. |
| `GET`, `POST /api/play/...` | The play view: see `studio/play_api.py`. |
| `GET /api/prompts/...` | The prompt sections and variants. |
| `POST /api/runs`, `/api/samples` | Start a run, or add a sample. |
| `POST /api/runs/<name>/archive`, `/api/samples/<name>/archive`, `/api/archive/<name>/restore` | Archive and restore. |
| `POST /api/sweep` | The sweep (see below). |
| `DELETE /api/archive`, `/api/archived-samples/...` | Delete for good. |

The server does the work and saves it; the page only reads and asks. A long job (a run, a batch) runs in a
background thread, and the page reads its progress on its timer.

## Sweep

`sweep.sweep` clears runs, the archive, batches and their logs, and rounds. It keeps samples, prompts and
games, so starting again costs nothing but new calls. A run, batch or round that is still running is left
alone.

## Tests

`tests/` runs with `uv run pytest`. The tests use small fake models (a counted fake `ask`), so they never
call a real model. `uv run ruff check .` checks the code. Both must pass before a commit.

## Where to change things

- A new tool: a module in `tools/`, its settings in `settings.py`, its prompt section in `prompts/`, and a
  step in `runs.run_sample`. Add its name to `names.md` first.
- A new field in a summary: `runs.py` writes it; the studio reads it in `views/` or `page.html`.
- A new route: `server.py`, with a test in `tests/` for the function it calls, not for the HTTP handler.
