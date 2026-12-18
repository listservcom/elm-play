# Working in elm-play

elm-play is for learning. Start from almost nothing and grow by the smallest change that teaches the
most.

## Read first

- [play-policies.md](play-policies.md): the decisions and rules to follow.
- [studio.md](studio.md): the UI, before any change to the page or its styles.
- [play.md](play.md): the backend, before any change to the code under `src/play/`.
- [names.md](names.md): the words. Use them exactly. Names are for core concepts only: a new core concept gets its name there before it gets code. A small action or detail does not need a name.

## While working

- Add only what a sample needs now. No security, migrations or edge cases.
- Plain language in code, comments, docs and messages.
- Keys come from the environment. Everything a run makes goes in `work/`, which git ignores.
- Do not add a new note file. Update the doc the change belongs to: `studio.md` for the UI,
  `play.md` for the backend, `play-policies.md` for a rule that later work should follow, `names.md`
  for a word.
- When a change replaces something a doc describes, update the doc in the same change.
- New UI goes flush, on the shared indents and heights, with tokens for colour and size. See
  `studio.md`.

## Before a commit

```
uv run ruff check . && uv run pytest
```

Both must pass. Then commit and push as `Claude <noreply@anthropic.com>`; see play-policies.md.
