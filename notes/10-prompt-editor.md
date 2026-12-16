# 10: Prompt editor, copy buttons, quieter layout

- Scroll bars are hidden everywhere. Scrolling still works.
- A collapsed rail shows only its toggle.
- Request and response panes have a copy button. It copies what the pane shows: JSON in json
  mode, the text otherwise.
- The prompt view has base, add, and full tabs. Base and add are editable in place. Full shows the
  whole prompt with drafts included.
- Edits are drafts. They are kept in the browser until you save or revert. The save and revert
  buttons appear only when there are changes, and their slots stay in place.
- Saving writes the prompt file (`POST /api/prompts/<step>/<base|addons>/<name>`). Only existing
  prompts can be saved.
- Base and add-on choices moved to the config view.
