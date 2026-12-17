# 57: one add-on, and declared sections

**Question.** Can the prompt store take a fixed, declared list of sections, with one add-on per run?

**Smallest change.**
- Sections are declared in `prompts.py`: `DEFAULT_SECTIONS = ("base", "addon")`, and `STEP_SECTIONS` for per-step lists (empty for now). `sections_for(step)` reads them. The server, the editor and the checks use this list.
- The folder `addons` is renamed `addon` on disk, for both steps.
- Settings hold one `addon` (a name, or none) in place of a list. The CLI takes one `--addon`.
- A run records one add-on (id and name), or none.
- The editor chooses one add-on from a list that starts with "none". The page drops a saved `addons` list on load.

**What we saw.**
- Tests pass with ruff. A new test checks that an undeclared folder is flagged.
- In the browser: choosing an add-on shows its text and notes, a new add-on is created and chosen, and "none" hides the text. The full tab shows the base only when none is chosen.

**Keep or undo.** Keep. Next: the rename from step to tool, which NAMES.md already describes.
