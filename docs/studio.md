# The studio: a guide to the UI

The studio is the page you open at `http://127.0.0.1:8765` after `play studio`. It shows samples, their
runs, the sets and batches, and the prompts and settings that make them. This guide says what the
pieces are, where they live, and the rules every new piece of UI follows. Read it before you add or
change a component.

Words used here (sample, run, tool, step, game, round, turn) are defined in [names.md](names.md). The UI
sometimes shows a friendlier word: "file" for a sample, "runs" for the runs of a file, "tries" for turns.
The code keeps the names in names.md.

## Files

| File | What it holds |
| --- | --- |
| `src/play/studio/page.html` | The page: its markup, the page's own styles, and the main script (state, the click handlers, the top bar, the rails, the workspace). |
| `src/play/studio/ui/tokens.css` | Every colour, font, indent and fixed size. Change a look here, not in a component. |
| `src/play/studio/ui/shell.css` | The shared shell styles (the wide-shell helpers). |
| `src/play/studio/ui/shell.js` | Small shared markup helpers, such as the rail header. |
| `src/play/studio/ui/icons.js` | The icon manifest: lucide icons by name, and the `icon(name)` function. |
| `src/play/studio/views/graph.js` | The graph drawing (cytoscape) and its menu. |
| `src/play/studio/views/prompts.js` | The prompt rows, the variant editor, the design view's rails. |
| `src/play/studio/views/runs.js` | The run view's left rail: the file list and the run list. |
| `src/play/studio/views/play.js` | The play view: its own two rails, the board (with each player's levels), the answer keys, the rounds and the verdicts, and the learned tab (noticed findings, kept ones, promoting one). Its right rail reuses the run view's tool cards (`card()` in `page.html`, given the turn's run), with tools and player toggled from its header, and the tools as icons when it is closed. |
| `src/play/studio/ui/play.css` | The play view's styles: need rows, the tally, the sentences, the player sheet. Tokens only. |

Scripts load in this order: `tokens.css`, `shell.css`, `icons.js`, `shell.js`, then the views, then the
main script in `page.html`, then `views/play.js`, which needs the main script's helpers. Nothing is built. The page is served as it is by `server.py`.

## The shell

The page is one column: a top bar, then the shell below it.

- **Top bar** (42px, `--bar-h`). On the left: the sample's name (the title slot is absolute, so a long
  name does not move the tabs). In the middle: the view tabs, **design**, **run** and **play**. On the right: in
  run view, the sweep button; then the ellipsis, which hides the bar; then the theme button. The
  ellipsis is a fixed button, so it stays put when the bar slides up. Its position follows the
  controls next to it (`--fab-gap`).
- **Left rail** (290px). It holds the list: the sample list with its runs. Its header holds the panel
  toggle, then the mode buttons. It collapses to 52px, showing
  only its toggle.
- **Workspace** (the middle). Its header (36px, `--hdr-h`) holds the title of what is open, its
  tabs, and its controls. Under the header, the sub-bar (`--hdr-h`, as tall as the header) holds the
  mode tabs of the prompt and the buttons that act on the part in view.
- **Right rail** (290px, mirrored). Its header holds the gear (the settings) and, in run view, the
  messages toggle. Its body holds the settings when the gear is on, then the steps and the selected
  detail. When the messages are open, they replace the steps. It collapses to 52px, showing only its
  toggle, on the far right.

The **design** view is for changing things: the left rail lists the four tools (read, compress,
transcribe, extract), the workspace holds each tool's prompt and config, and the right rail holds
the notes and the runs that used a prompt. The **run** view is a record: it shows what a run actually
sent and got back, and it can't change anything there. The left rail lists files and their runs. The **play** view runs games: see [game.md](game.md).

## Sizes and indents

All sizes come from `tokens.css`. Do not type a size in a component when a token exists.

- **Indents.** `--indent-l` (14px) is the left edge of every bar, header and row. `--indent-r` (8px)
  is the right edge. `--in` (18px) is the inset of a list row. A bar and a header use the indents;
  a row uses `--in` on its left.
- **Heights.** `--bar-h` (42px) is the top bar. `--hdr-h` (36px) is every top header: the rails' and
  the workspace's, so their borders line up. `--sub-h` is gone: a sub-bar is the row under a header
  (the rail's filter, the workspace toolbar, pane and section headers). It is `--hdr-h` too, so the rows
  line up. `--sub-ctl` (28px) is a button in a sub-bar.
- **Controls in headers.** `--hdr-ctl` is a button in a top header (28px: 4px clear above and below).
  `--sub-ctl` is a button in a sub-bar. `--hdr-glyph` (16px) is the glyph inside it.
  `--hdr-title` (170px) is the title slot: a long title is cut short, so the controls after it keep
  their place.
- **Icons.** `--icon-s` (22px), `--icon-m` (28px) and `--icon-l` (40px) are the button sizes for cards,
  toolbars and round actions. `--glyph-size` (18px) is the glyph. `--stroke` (2) is the line weight of
  every icon.

**New components go flush.** A rail or a workspace has no outer padding of its own. Its content takes
the indents from the tokens, so the leftmost and rightmost elements sit on the same edge as every other
view's. Use the header's indents for a bar or header, and `--in` for a list row.

## Colours and theme

Every colour is a token, in `tokens.css`. There are three palettes, each in light and dark:
**charcoal** (the default), **cobalt atelier** and **indigo and mustard**. A palette is set by
`data-palette` on the root, and light or dark by `data-theme`. Each palette block sets every colour
the studio reads, so no palette leans on another. The top bar's palette button picks one; the choice
is remembered. Add a colour to all six blocks (three palettes, each light and dark) or it won't
change with the palette.

- `--paper` is the page background, `--card` the raised surfaces, `--side` the rails, `--hover` the
  soft hover background.
- `--ink` is the main text (a warm charcoal in light, not black), `--soft` the secondary text,
  `--line` the borders and dividers.
- `--accent` marks what is selected or active. `--accent-soft` is the background for a
  selected chip or row.
- The primaries are shared by every palette and both themes: `--green` (met, done), `--yellow`
  (half), `--red` (missed, failed), `--blue` (playing). `--warn` is the text for a warning.
- `--tile`, `--tile-hover` and `--tile-press` are the backgrounds of a pressed or hovered tile.
- `--shadow` and `--scrim` are for popups and the overlay behind them.

No pure white (`#fff`) and no pure black. Test a new colour in both themes. The page sets
`color-scheme` from the theme, so native controls follow it too.

## Rules for every component

- **Flush.** Edges come from the indent tokens; nothing is padded from the outside (see above).
- **Shared heights.** A header and a sub-bar are both `--hdr-h`. Every row that sits under a header is
  a sub-bar, so the rails and the workspace line up in one band.
- **Tokens only.** Use the colour and size tokens. A new colour is a new token, added to both themes.
- **Scrollbars are hidden.** Scrolling still works; the page sets this for every element.
- **Empty states show nothing.** No placeholder text, no explanatory copy, no "nothing here yet". An
  empty list is an empty area.
- **No dropdowns.** Use chips for a choice among a few options, and a small popup only for a list of
  items (the set list is one).
- **No alerts or confirmations on archive.** Archiving moves a thing out of the way and can be undone
  from the archive. Deleting for good is different: it asks once, and the sweep arms before it runs.
- **Collapsed rails show only their toggle.** A rail's toggle keeps its place when the rail opens or
  closes.

## Controls

**Icon buttons.** Use `.ibtn`. It is flat: no background at rest, a soft `--hover` background on hover,
and the glyph in `--soft`. A selected icon takes the accent colour (`.on`). Every icon button has a
short `title` (one or two words, like "files / runs" or "copy the run"). The tooltip shows after 900
milliseconds and hides when the control is pressed or left. Do not add a label next to an icon.

**Icons.** Icons are lucide line art, by name, in `ui/icons.js`. To use one, add its name and path
data to the `ICONS` object there, then call `icon("name")` in markup, or put `data-icon="name"` on a
button in the static HTML. Do not add another icon set.

**Chips.** Use `.pill` for a choice of settings (a model, a reasoning level, a repeat count) or for a
selection among a few options. The selected chip uses `.pill.on`: an accent-soft background, the
accent text. Do not use a chip as a button for an action.

**Tabs.** Use `.tabs` and `.tab`, and only that style. A tab sits in a header: transcribe and extract
put their tabs (text, issues, prompt, call, response, prompt | config) in the workspace header after the
title slot. The selected tab takes the ink colour and a 2px teal line on the bottom edge, aligned with
the bar's bottom border. When a header has tabs, the tabs start at the left edge so the buttons on the
right have room.

**Rows.** A list row (a sample, a run, a set, a batch) uses the `--in` indent on its left, with its
name first, its state next (a dot, or a word such as "done", "running" or "failed") and its counts on
the right. The selected row takes `--accent-soft`. A row's buttons appear on hover and, if they are
actions, sit at the right end of the row.

**Prompt row.** Under the workspace header: the base | add-on | full tabs on the left, and on the right,
in this order, revert, save, the clone button, and the trash button. Clone and trash are always the
last two, at the far right.

**Popups.** A popup is a small card on `--card` with `--shadow`, shown over the page and closed when
you press outside it. The set list is one.

## Behaviour

The page is one script. `renderAll()` redraws the top bar, the rails and the workspace from `state`.
The page redraws about every 1.5 seconds, so a control must not depend on its element surviving a
redraw.

- **State.** `state` holds what is shown. Values the user chooses that should survive a reload are
  kept with `remember(key, value)` (in the browser) or `keep(key, value)` (which also redraws).
- **Clicks.** Clicks are handled by one listener per area, looking for a `data-` attribute:
  `mainClick` is on the workspace and the right rail, the rail's listener is in `page.html` (rail
  rows and their buttons), and the top bar has its own. To add a control, give it a `data-` attribute
  and handle it in the listener of the area it sits in.
- **Tooltips.** A tooltip is one element (`#tip`). It reads each control's `title`, moves it to
  `data-tip`, and shows it after 900 milliseconds. Set the `title` and nothing else.
- **Swipe.** A card or row can be swiped to archive. A click that follows a swipe is not a click.
- **Tests.** The pytest suite covers the backend. Browser checks are not in the repo yet: they were
  Playwright scripts run against a test studio, and they checked that the page raised no errors, that
  elements sat where expected (by measuring their boxes), and that the main actions worked. Add those
  to `tests/` when we want them kept.

## Things to know before you change the UI

- The top bar's ellipsis button is fixed, so its position is set by `--fab-gap`. A control added to the
  top bar must leave room for it, or move `--fab-gap`.
- The rails collapse to 52px. A header inside a collapsed rail shows only the toggle, which is
  positioned by its own rule (`aside#rail.collapsed`, `aside#steps.collapsed`).
- In run view, the right rail's messages take the steps' place while they are open. The workspace
  header keeps only a dot for a failed run or a graph problem; the messages are in the rail.
- **Graph problems.** The rail's messages list them first, one row per id that is not a node, with the
  edges that point at it. Picking a row lights that id's dashed red ghost in the drawing with its edges,
  and fades the rest; picking it again clears it. The drawing shows the ghost too, so the problem is
  visible without the rail. The problem list is not repeated as warnings in the messages.
- The design view and the run view share the rails and the workspace. Hide an element in one view
  with `body[data-view="..."]` rules, not with a separate page.
