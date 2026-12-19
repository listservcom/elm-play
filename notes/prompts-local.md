# Prompts are local

Prompts live in `prompts/`, which git ignores (see `.gitignore`). Commit `036a180` untracked them and
removed the copies from the repo. Keep it that way:

- Don't add `prompts/` back to git, and don't `git rm`, `git add -f`, or stage anything under it unless
  the user asks.
- Pushes and pulls leave `prompts/` alone.
- If generated prompt assets should be in git later, copy them to a tracked folder (for example
  `exports/`) at that time, rather than tracking `prompts/` itself.

## How the app reads prompts (`src/play/prompts.py`)

- Layout: `prompts/<tool>/<section>/index.json` and `prompts/<tool>/<section>/<name>.md`. Tools are
  `transcribe` and `extract`. Sections are `base` and `addon`.
- The `.md` files are the source of truth. `index.json` keeps stable ids and notes. When the index is read,
  it is brought into line with the folder:
  - a `.md` with no entry gets one: a new id, its file name as its name, its modification time as
    `created_at`, and `created_at` is never changed after that;
  - an entry whose file is gone is dropped, with a warning in the log, not an error.
- So saving a new prompt is just writing a `.md` into the folder. The studio picks it up with no index edit.
- `_archive/` folders are not read.
- A run's base defaults to the oldest `created_at` in `prompts/<tool>/base/`. No prompt name is fixed in
  code. A new file is newest, so it does not change the default.
- `prompts.check(tool)` reports the index as written: entries with no file, files with no entry, and
  folders that are not sections. Use it to see what the sync fixed.
- The studio's `/api/prompts` reads every variant's text. With the sync, a missing file no longer breaks it.

## After a change

Restart the studio after changing Python, not only the prompts. The index syncs on read, so a prompt file
edit needs no restart.
