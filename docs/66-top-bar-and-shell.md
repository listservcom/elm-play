# 66 — the top bar and the shell

Question: the views mixed their own controls, and the theme button sat in each view's header. Can the app have one top bar and one shell?

Smallest change:
- The body is a column: a top bar, then the shell (the left rail and the workspace).
- The top bar has design | run on the left and the theme on the right. Its fab, at the bottom edge of the bar, hides it, and the content slides up. Hidden, the fab moves to the top right. Open or closed is remembered.
- The view switch is remembered too. Design shows a placeholder for now, and the rail is hidden while it is shown.
- The theme button is gone from the run header and the sets header.

What we saw: the theme button sits in the top bar, the fab hides and shows the bar, design hides the run rail, and run brings it back. Lint and tests pass.

Next: the shared header component, so the run view's headers line up with the rail headers.
