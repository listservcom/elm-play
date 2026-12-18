# 08: Panes, responses, and the files rail

- Each call now keeps its request (what was asked, with page names but not page data) and the
  whole response from the service. Both are in `call.json`.
- Transcribe and extract have a response tab with the raw JSON. The call tab shows Request and
  Response. Each has a button in its header to switch between text and the JSON.
- Pane headers show values: token counts in, and for responses the latency too.
  Compress shows the total size of the before and after pages.
- Two-pane views have a line between the panes that can be dragged, and each view remembers its width.
- The rail has two modes. Files lists the samples; picking one shows the runs for that file.
  The runs mode can be cleared back to all runs.
- The light and dark toggle sits at the top right of the main area.

Runs made before this change have no stored request or response. Their call tabs show empty values.
