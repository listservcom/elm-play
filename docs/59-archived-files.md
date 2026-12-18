# 59 — archived files show in the archive

Question: a file swiped off the list has no run, so the archive view could not show it. Can it be seen and deleted there?

Smallest change: the archive view also lists the files in work/archived-samples/. Swiping one left deletes it for good. Emptying the archive also clears these files. The archive button shows when there are runs or files.

What we saw: the archive lists archived files, the delete route removes only the named file, and a bad name gets a clear message. Lint and tests pass.

Still open: restoring an archived file to the list. Nothing does that yet.
