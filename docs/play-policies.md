# play policies

The rules to follow when you change this project. Each one is a decision we made and kept. When a rule
changes, change it here first, then the code. Agents read this with [agents.md](agents.md).

## Working on the project

- **Learning first.** The project starts from almost nothing and grows by the smallest change that
  teaches the most. Add only what a sample needs now. No security, migrations or edge cases until a
  sample needs them.
- **Words.** Use the words in [names.md](names.md), exactly. A new idea gets its name there before it
  gets code. When a word changes, change it in names.md first.
- **Plain language.** In code, comments, docs and messages. Short files that read top to bottom.
- **Keys.** Keys come from the environment (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`). Never write a key
  into a file, print it, or commit one. Never commit `.env` or any file that may hold a secret.
- **Work folder.** Everything a run makes goes under `work/`, which git ignores. Never commit `work/`.
  Delete it to start fresh.

## Commits and checks

- Run `uv run ruff check . && uv run pytest` before a commit. Both must pass.
- Commit a tested, significant change when it is ready. Small visual tweaks can wait until several
  are done.
- Commit with a plain message that says what changed. The commit message is the history; there is no
  note for each commit.
- Push to `origin main`.
- Use the commit identity `Claude <noreply@anthropic.com>` (`git -c user.name=Claude -c
  user.email=noreply@anthropic.com commit`).

## Documentation

- [studio.md](studio.md) describes the UI: the shell, the components, the styles. Update it when a
  component or a style rule changes.
- [play.md](play.md) describes the backend: the pipeline, the modules, the files, the routes. Update it
  when a module, a file or a route changes.
- This file holds the decisions. Add a rule here when a decision should shape later work.
- [names.md](names.md) holds the words.
- [notes.md](notes.md) keeps the decisions, lessons and open items from the project's history. Put a new
  decision into the policies or the guide it belongs to, and an open item into notes.md.

## Runs and their records

- **A run is a folder.** Each run keeps what each tool took in and gave out, a summary and a log, in its
  own folder under `work/runs/`. Nothing is written to a database.
- **Prompts are versioned.** A run records the variant id and version of each prompt part it sent. Saving
  a prompt writes the version every later run uses; "save as a new version" keeps the old one as it was.
- **The run view is a record.** It shows what a run sent and got back. Prompts and settings are changed
  only in the design view.
- **Messages go to the run's log.** Each run's events (started, each step, each failure, each problem,
  finished) are written to its `log.jsonl`. Errors and warnings show in the studio's right rail.
- **Failures are kept.** A failed run is saved with its error, not thrown away.
- **Compress never makes a picture bigger.** A picture that gains nothing from compression is kept as it
  was.
- **Unclear marks are re-read.** A transcribe mark that says a character is unclear can be read again at
  the original size; the setting decides how often.

## Batches

- **The parallel setting is for the whole batch.** It limits the model calls in flight at once, across all
  the samples of a batch, not per sample. Local steps (read and compress) are not counted.
- **Order decides the queue.** Calls are queued in sample order, so earlier samples finish first.
- **One failure stays with its sample.** A failed sample is marked failed; the batch carries on. A failed
  sample can be run again as a new batch, and the history of the old batch stays.
- **Batch history is kept.** Batches stay in `work/batches/` until the sweep clears them.

## The sweep

- The sweep clears runs, the archive, batches and their logs, and rounds.
- It keeps samples, prompts and games. Starting again costs only new calls.
- It is armed by one press and runs on the second, so it cannot happen by accident.
- A run or batch that is still going is left alone.

## Studio rules

These are the UI rules the studio follows. The details, sizes and tokens are in [studio.md](studio.md).

- **Flush layouts.** Rails and workspaces have no outer padding; edges come from the indent tokens.
- **Shared heights.** Top headers are one height; smaller headers are another. A row under a header takes
  that height.
- **Chips are for settings.** A chip is a choice of settings or a selection among a few options, not an
  action.
- **Icon buttons are flat.** They have no background at rest, a short title (tooltip) and, when selected,
  the accent colour.
- **No dropdowns.** Use chips, or a small popup for a list.
- **No alerts or confirmations on archive.** Archiving is reversible; the archive view restores.
- **No explanatory copy or placeholder text.** An empty state shows nothing.
- **Colours come from tokens.** No pure white or black. Every colour works in light and dark.
- **Scroll bars are hidden.** Scrolling still works.
