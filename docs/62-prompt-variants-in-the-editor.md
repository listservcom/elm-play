# 62 — variants in the editor: rename, clone, delete, and a notes rail

Question: how do you rename, clone, and delete a variant in the browser, and where do its notes go?

Smallest change:
- The editor has two bars. The tool bar holds prompt | config and play. The detail bar holds base | add-on | full, with save and revert and the notes toggle on its far right.
- Each variant's name is an input. Renaming it renames the `.md` file too. The id stays the same, so runs that recorded the id still resolve. Settings that point at the old name follow the new one.
- Clone makes a copy named "<name> copy" (then "<name> copy 2", and so on) with the same text and notes, and switches to it.
- Delete moves the file to `_archive/<id>-<name>.md` and removes it from the index, so nothing is lost. Deleting the base in use hands over to another base. Deleting an add-on in use switches it off. The last base can't be deleted.
- Notes live in a right rail that opens from the detail bar's toggle. The rail uses the shared work shell and remembers its open state. On a phone it covers the whole screen.

What we saw: clone, rename and delete work in the browser, and the deleted file is in `_archive/`. The rail toggles and persists across a reload, and on a 400px screen it fills the view. Lint and tests pass.

Still open: the prompt store has no tests for a rename that collides with an archived name.
