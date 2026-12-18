# 21: Prompt versions

- A version is a named copy of every base prompt, or every add-on, for a step. Base and add-ons are versioned separately.
- Files: `prompts/<step>/versions/<base|addons>/<name>/*.md`, and `_current` holds the name in use.
- Save a version with the up-from-line icon in edit mode. Unsaved edits are saved first, so the version holds what is on the page.
  Names are 1 to 40 letters, numbers, spaces, dots, dashes or underscores, and are unique ignoring case.
- Click the dot and name at the left of the header to pick another version. It is disabled until there are two versions.
  Picking copies that version over the live prompt files, so the next run uses it.
- Runs still read the live files, so the run code did not change.
- Only the detail header has versions. The settings editor's prompt tab does not.
