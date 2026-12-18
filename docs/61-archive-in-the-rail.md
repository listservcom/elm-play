# 61 — archive as a filter in the file rail

Question: the archive lived in the main pane and mixed with active files, and wide rows needed a long drag to archive. Can the archive sit in the file rail, and can a thumb-length swipe do the job?

Smallest change:
- The swipe commits at 96px (or 40% of the row if that is shorter), or on a flick of 24px or more. The old threshold was a share of the row, so wide rows needed a 300px drag.
- The rail header shows an archive toggle only when something is archived. In archive mode it lists only archived files, drawn with the same row size and layout as active ones. The header adds restore-all and delete-all icons with tooltips. Delete-all arms on the first press (the icon turns red for 3 seconds) and deletes on the second, so there is no dialog.
- Empty archive reverts to the active list.
- Restoring a file also brings back the runs archived with it.
- A global `[hidden]` rule, since the button classes were overriding the attribute.

Still in the main pane: archived runs. They move to the rail when runs get the same treatment.

What we saw: archive a file with a 110px swipe, the toggle appears, the archive lists only that file at 289×60 (same as active), restore-all returns it, and the toggle hides. Lint and tests pass.
