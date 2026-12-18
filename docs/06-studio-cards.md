# 06: Studio step cards, compress, and drop zone

What changed in the studio:

- "shrink" is now "compress". Compress keeps the original size when the longest side is 0. Its settings are 1200, 1600, 2400, or original.
- Each step card shows its number, name, and the settings it ran with (or would run with).
- A gear (lower right, on hover) opens that step's settings as chips. Changes are remembered in the browser.
- A play button (middle right, on hover) runs from that step, reusing the open run's earlier steps. It spins while running.
- JSON and drawn graph views, and compact and full keys, are icon toggles with no labels.
- "+" picks files to add. The runs list on the left is a drop zone for files.

Old runs with a `2-shrink` folder will not show their compress step. Run `play delete --all --yes` to clear them, or leave them.
