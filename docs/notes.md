# Notes

This file replaces the stage notes that used to sit in this folder. It keeps what still matters for
understanding and developing `play` and the studio: the decisions and why we made them, the lessons from
testing, and what is still open. How things are now is in [studio.md](studio.md) (the UI) and
[play.md](play.md) (the backend). The rules to follow are in [play-policies.md](play-policies.md). Words are
in [names.md](names.md).

Each entry gives the decision, and where it matters, the reason. Commit messages hold the step-by-step
history.

## Decisions and their reasons

### Runs, prompts and tools

- **Runs are folders, not a database.** A run is a folder you can open and read, so we can compare runs
  without tools. Failed runs are kept with their error.
- **Run from a step.** A run can start from an earlier run's output at any step. The steps before it are
  copied with their settings, so only the rest costs calls. That makes a fair test of a change to extract.
- **A tool is the thing; a step is its place in a run.** Read, compress, transcribe and extract are tools,
  each with settings and a prompt. "Step" stays for position: "run from step 3", the step cards, the summary's
  `steps`.
- **Prompts are sections of variants.** Each tool's prompt has named sections (base, add-on). Each section
  is a folder with an index and one file per variant. A variant has a stable id, so renaming it keeps every
  reference that recorded the id. A section left out of a prompt is skipped, which is not the same as an empty file.
- **Prompt versions.** A saved prompt is a version; the version that is saved as selected is the one later
  runs use. "Save as a new version" keeps the old one. Runs record the version of each part they sent. The
  first time versions were introduced, the live files became version v1, so existing prompts did not change.
- **One source of prompts.** The design view is where prompts are edited; the run view shows what a run
  sent. The run view should not edit anything (see the open items).
- **Read again when unclear.** Transcribe can read an unclear sample again at its original size. The check
  counts a `?` that stands in for a character inside a word or a number (such as `89?A2`), and `[unclear …]`
  lines. A `?` that ends a sentence is not counted. The re-read is off by default.
- **Extract's pages.** Extract can send the pages the text came from: always, only when the transcript has
  unclear lines, or never.
- **Labels and temperature.** Node and edge labels are `l` in the compact form, like `s` and `t`. Temperature
  is a setting per tool (default 0). Reasoning models refuse a temperature, so it is sent only when reasoning
  is `none`; the newest Claude models reject any value but their default, so it is never sent to them.

### Pictures and pages

- **Pages are made small.** A page is turned upright and scaled until its longest side fits (1600px by
  default). Phones store rotation separately, so the upright step is needed before anything else.
- **Compress never makes a picture bigger.** A picture that gains nothing is kept as it was. A JPEG may be
  written even if it is larger than the original, so the longest-side limit still holds.
- **Scanned PDFs are read by their sheets.** A PDF with its own text is read as text; a scan is one page per sheet.

### Stability and batches

- **Items are matched by content.** Node ids are made up fresh in every run, so a node is matched by its label
  (or its extra keys), and an edge by its two ends and its label. A node with neither is a one-off in every run.
- **The batch limit counts model calls, not samples.** The parallel number is for the whole batch, so five
  samples with two in parallel run two calls at a time across all five. Local steps are not counted.
- **Batches keep their history.** Each batch is kept in `work/batches/` with its settings, so a set's history
  can be compared. The sweep clears it.
- **A failed sample stays failed.** The batch carries on; the failed sample can be run again as a new batch.
- **A batch records the prompt versions that were current when it started**, so a copied digest says which
  version ran.
- **The batch list lives in the rail.** A set's batches grew the workspace's top, so they moved to the left
  rail, and picking one shows its samples.

### Archive, swipe and the sweep

- **Swipe a file to archive its runs.** The file leaves the list and waits in the archive. Swiping a run
  archives that run. Nothing asks for confirmation, and an archived item can be restored from the archive view.
- **The archive is in the rail.** A toggle in the rail's header shows the archive only when something is
  archived. Long swipes were a problem with wide rows, so the swipe commits at 96px (or 40% of the row if that
  is shorter), or on a quick flick.
- **The sweep keeps samples, sets and prompts.** It clears runs, the archive, batches and their logs. A run or
  batch still going is left alone. Starting again then costs only new calls.

### Logs and messages

- **Each batch and each run has a log.** Both are `.jsonl`, one event per line: time, level, tool, message.
  Batch logs are in `work/logs/`; run logs are in the run's folder.
- **Messages sit in the right rail, not the workspace.** A run's errors and warnings are pinned at the top of
  the rail's log, and the workspace header keeps only a dot for a failed run.
- **Copy buttons give a digest, not the raw data.** A digest is short text for pasting into a chat: numbers and
  the graph, with no image bytes, no prompt text and no raw request or response.

### The graph view

- **Three modes:** json, drawn and panes. Panes shows nodes on the left and edges on the right, each scrolling on
  its own with a draggable divider.
- **Ids and labels are separate toggles.** Both are remembered, and both can be on or off.
- **A click marks, and the drawing stays put.** A single click on a node or edge only updates the header and marks the
  item orange. The drawing does not change on a click. (A bug once made every click reset the view: a container
  carried attributes that the view's own selectors matched.)
- **Ctrl-drag moves a node with the targets it points to**, except targets that also point to another node. A
  tap right after a ctrl-drag is ignored.
- **Layout is saved** and reused after a reload and across switches. Reset clears it and lays the graph out again,
  spreading the nodes to fill the pane at normal zoom, with an overlap pass that keeps dots and labels apart.
- **Highlighting** dims everything except a node or edge and its neighbours, in place, without redrawing. A
  right-click menu offers Show neighbours and Unfocus.
- **Labels are small and quiet.** Node labels are 10px, edge labels 9px, both at 80% opacity. A label longer than
  24 characters is cut, and its full text shows on hover in a small note.
- **Tooltips show on hover only.** A press hides any tooltip and stops new ones until it is released.
- **Edge labels turn to follow their edge.** The drawing re-reads its colours when the theme changes.
- **The drawing can be saved as a PNG** on the card colour of the current theme.

## Lessons from testing

- **Cytoscape draws a halo on a tap** that looked like a second selection. The halo is off; only the colour changes.
- **Selectors can match attributes you didn't mean.** A container with `data-ids` was matched by the ids
  button's selector. Give a container's attributes names that no control selects.
- **A default folder bound at import time** made a test that changed the folder have no effect. Pass the folder
  in as an argument.
- **Playwright's `fill` does not fire a change event.** A test that needs the change must dispatch it.
- **Ruff flags `timezone.utc`** (UP017); use `datetime.UTC`.
- **Hidden controls keep their space on purpose.** A hidden archive button still takes its slot, so the buttons
  beside it do not move. The `[hidden]` attribute alone does not hide an icon button, which sets its own display;
  the hiding needs a rule of its own.
- **Test studio ports clash.** Kill a test server by its command line before starting another on the same port.
- **Tests that count files must list new files.** A new file in a run's folder means updating the expected lists.

## Still open

These are open as far as the notes and the code show. Check each before you start on it.

- **The settings in the run view's right rail are editable.** The run view is meant to be a record, so these
  should be read-only there, or the rail should say they belong to design. (See the run view in
  [studio.md](studio.md).)
- **Rail doesn't open itself on a failure.** The dot in the header points to it; nothing else does.
- **Labels for some controls.** Step cards, file rows and batch rows still have no tooltip label.
- **Transcribe's issues tab flags any line with a `?`,** while the re-read counts only the `?` inside words or
  numbers. The tab and the re-read should use the same rule.
- **Log lines for a batch's runs in the run view.** A sample's log is shown; the runs of a batch are not yet
  listed with their own logs.
- **Batch status per sample** has been checked only with finished runs. Check queued, running and failed with
  runs in progress.
- **Prompt rename collisions with archived names** are untested.
- **Swipe feel** (the flick speed and the drop arrow) was tuned by eye. Try it on a touch screen and on a trackpad.
- **Re-read works on the whole sample,** not on single pages, and digests do not yet show that a re-read happened.
- **The prompt change for `?` marks** (ask for `?` in place, do not guess) was to be saved as a new prompt version.
- **Browser checks are not in the repo.** Keep them in `tests/` if we want them kept.
- **Set list popup rows are not swipeable.**
- **Compress and read in design:** read has no settings, so it has no header. Confirm that is what we want.
- **Root `AGENTS.md`** moved to `docs/agents.md`; agents that read the root file will not find it unless a
  pointer file is kept at the root.
