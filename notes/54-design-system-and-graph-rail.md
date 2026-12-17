# 54: studio design system, shell, and graph settings rail

## What changed
- `src/play/studio/ui/` holds the shared look and shell, served from `/ui/`:
  - `tokens.css`: colours, fonts, indents (`--indent-l`, `--indent-r`), fixed heights (`--bar-h`, `--head-h`), rail width, icon sizes, stroke.
  - `icons.js`: the icon manifest by name (lucide), `FUNCTION_ICONS` (what each function uses), `iconFor(fn)`. Duplicate entries removed.
  - `shell.css` and `shell.js`: the work shell (main column plus flush right rail), the rail's title row, and settings rows. In a narrow shell (container query) the rail covers the main column instead of narrowing it.
- `server.py`: `/ui/<file>` serves only `.css` and `.js` files from `ui/`.
- Graph settings rail: a gear in the drawn-graph header toggles it. While it is open the drawing shows a sample (the node with the most edges and its direct edges). Settings: node size, node colour, label size, label fade. They apply as a style change (no relayout) and are remembered.
- The sample never overwrites the saved layout of the whole graph (`saveLayout` returns while the rail is open).

## Not in this change
- Edge-label rotation (`data-rotate`) is still uncommitted from the earlier request.

## First module split
- The graph code moved out of `page.html` into `src/play/studio/views/graph.js` (about 320 lines): the header controls, the rail markup, the label and layout helpers, the drawing, and the sample.
- `server.py` serves `/views/<file>` the same way as `/ui/<file>` (one folder deep, .css and .js only).
- `page.html` loads `/views/graph.js` before its main script.
- Checks after the move: page loads with no errors, rail and sample check passes, rotation check passes, ruff and pytest pass.

## Second module split
- The prompt code moved into `src/play/studio/views/prompts.js`: the drafts, the prompt panel (run record or editor), the editor and the save, version and setting helpers.
- The page's main click, input, keydown and change listeners stay in `page.html`: they wire every view, not only prompts.
- `page.html` loads `/views/prompts.js` after `graph.js`.
- Checks: page loads with no errors; prompt panel, editor, composed text and drafts run without errors; rail and rotation checks pass; ruff and pytest pass.

## Third module split: runs
- The runs functions moved into `src/play/studio/views/runs.js`: the run choice and selection (`runsOf`, `runForFile`, `syncMain`, `chooseRun`, `selectFile`, `runFile`, `runRow`), the list drawing (`drawRuns`), and archiving (`archiveFile`, `archiveRun`, `deleteArchived`).
- The click handler, the filter, the swipe gestures, the viewer and the split panes stay in `page.html`: they wire the whole main area.
- A bad extraction first removed the viewer's `openViewer` header and two runs functions. It was repaired by restoring the text from the earlier copy, after checking that no function name is missing.
- Checks: every view file parses; the page has no errors; prompt, rail and rotation checks pass; the viewer opens and closes with Escape; ruff and pytest pass.
