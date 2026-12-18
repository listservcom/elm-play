# 56: prompt variants in code

**Question.** Can the prompt store follow the layout in note 55: sections with an index, one file per variant, ids that references use?

**Smallest change.** `prompts.py` now reads and writes `prompts/<step>/<section>/index.json` and `<name>.md`. Old `versions/` folders move to `_archive/`. Runs record `prompts_used` (the id and name of each base and add-on). The studio editor edits text and notes in place, creates variants, and switches add-ons on and off in the prompt tab. The version popups and their routes are removed.

**What we saw.**
- The migration only added an index to each existing folder. The live files did not move.
- A new add-on is created and switched on, its text saves in place, notes save on leaving the box, and switching off works (checked in the browser).
- Tests: prompt store (create, rename keeps id, unique names, notes and time stamps, check, migrate, record). All pass with ruff.
- Found while testing: the `record` default folder was bound at import time, so a test that changed the folder had no effect. Fixed by passing the folder in.

**Keep or undo.** Keep. Next: decide how a step names its sections (not yet), then manifests (see note 55, a proposal only).
