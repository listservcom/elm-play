# 48 — One source for prompts; the run view is a record

- Each run records the version of each prompt part it sent (`prompt_versions` in summary.json).
- The run view is read-only. It shows the prompt that run sent and the versions it used. No pen, clock, save or version controls.
- Each step's settings prompt tab is the editor. Save writes the selected version (the one every later run uses). "Save as a new version" names a new version and selects it; the version it was made from keeps its text.
- The version chip shows "edited" while the text differs from the saved version.
- The first time, the live prompt files become version v1 for each part, so existing prompts stay as they were.
