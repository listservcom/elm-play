# 26: Sets mode

- The layers icon in the rail header switches between work (one file at a time) and sets (batches).
- Sets mode: the rail widens to two panes, files and the set. Clicking a card moves it across. The set name is an editable title;
  the list icon (when there is more than one set) opens a popup to switch, the plus makes a new set, and the x in the popup deletes one.
  Sets are saved on the server in `work/sets/`.
- The header: play (run the set), a repeat stepper (1 to 20), and reasoning chips. Reasoning and model apply to transcribe and extract in a batch.
  The gear popup has model, repeat from (extract or everything), and how many run at once. The compact/detailed icon and the
  `done / planned` count are on the right. Everything is remembered.
- One row per file: a dot per run (hollow queued, spinning running, filled done, red failed), then nodes and edges as ranges,
  tokens and seconds as totals. The play icon on a row runs just that file. Detailed shows one line per run; a line opens that run in work mode.
- A file's row shows its latest batch.
