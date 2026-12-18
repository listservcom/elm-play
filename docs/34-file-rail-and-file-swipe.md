# 34 · File rail, file swipe, and the clear-archive button

- A file row has a fixed right rail: the eye and play buttons sit in their own 26px slots, so the name never
  runs under them. They still appear on hover only.
- Swipe a file row left: its runs are archived, and the file leaves the list.
  - An uploaded sample moves to `work/archived-samples/`.
  - A built-in example stays in `examples/` (it is tracked in git), and its name goes in
    `work/hidden-samples.json`, which the file list skips.
  - A file with a run still going is not removed, so the run can finish.
- The round button in the archive view now shows a trash icon. It had no icon, so it looked like a blank disc.
