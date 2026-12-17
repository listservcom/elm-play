# 82 — short tooltips on controls

Question: the controls need short hints, shown after a long pause, in a subtle style.

Smallest change: one small tooltip element shows each control's title after 0.9 seconds of hover. It hides on press, on leaving the control, and when the control is redrawn away. The browser's own tip is taken away so the two don't both show. Short labels are added to the top bar, the left rail header, and the set and batch controls.

What we saw: with the add button, the tip appears after the pause, shows its label, and hides on leave. The page has no errors.

Keep. Open: labels for the remaining controls (step cards, file rows, batch rows).

Also in this stage: the read tool's panes are now Pages (left, the original) and Files (right, the output). A text output keeps Text on the right.
