# Working in elm-play

elm-play is for learning. Start from almost nothing and grow by the smallest change that
teaches the most.

- Use the words in NAMES.md, exactly. A new idea gets a name there before it gets code.
- Add only what a sample needs now. No security, migrations or edge cases.
- Plain language in code, comments and messages. Short files that read top to bottom.
- Each stage gets a note in `notes/`: question, smallest change, what we saw, keep or undo.
- Keys come from the environment. Everything made by runs goes in `work/`, which git ignores.
- Code names are clear (source, target); the model writes short keys (s, t). Pydantic aliases
  join the two.

Check before committing: `uv run ruff check . && uv run pytest`
