# 70 — the right rail: the run's steps

Question: the right rail should be the left rail mirrored. It closes to the right, and its toggle sits at the far right. What does it show?

Smallest change:
- `aside#steps` sits after the main column. It has the same 290px width, the same 36px header and the same button sizes as the left rail. It closes to 64px, and its toggle stays at the far right, 18px in from the edge, the mirror of the left toggle.
- Its header holds the gear (opens design) on the left and the toggle on the right.
- Its body lists the run's steps in order, with a check, a spinner, a cross or a dash for each, and a progress count and bar above.
- The left rail's collapsed rules are scoped to `#rail`, so they no longer touch the right rail.
- Design view hides the right rail, as it hides the left.

What we saw: open 290px, closed 64px, toggles 18px from the right edge in both states and at the same height as the left toggle. The gear opens design. The left rail still works with the right rail open. Lint and tests pass.

Not done yet: the step list only lets you pick a step, it does not show settings or a play button. The step cards in the main column still show the same information.
