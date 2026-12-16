# 29: Copy digests and sweep

- Copy icons put a short text on the clipboard, for pasting into a chat: no image bytes, no prompt text, no raw request or response.
  - set header: every file of the set, one short block each (numbers, problems, the first unstable items), and the count of log errors and warnings
  - a file row (hover): settings, prompt names with their version in brackets, tokens, seconds, stable % and one-offs, node and edge ranges,
    problems and errors counted across runs ("3 of 5"), the unstable items, and the combined graph in compact form
  - a run (work header): settings, steps and which were reused, tokens, seconds, problems, error, the graph in compact form
  - the single-run request and response panes keep their own copy icons
- A batch records which prompt versions were current when it started, so a digest says which version ran.
- The broom icon (both headers) sweeps the slate: it removes runs, the archive, batches and logs.
  It keeps sample files, sets, and prompts with their versions. Runs and batches still going are left alone.
  No dialog: the first click turns the icon into a check mark for 4 seconds, and the second click sweeps.
- Routes: `GET /api/digest?run=|set=|batch=&file=`, `POST /api/sweep`.
