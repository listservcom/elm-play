# 86 — sweep in the nav bar; the right rail's gear holds the settings

Question: the sweep belongs with the run view's controls, and the sets header's settings gear belongs in the right rail. The right rail's gear should show settings, not open design.

Smallest change:
- The sweep moves from the run and set headers to the nav bar, shown only in run view. The nav bar's ellipsis moves left of it in run view.
- The batch settings (model, reasoning, repeat from, temperature, parallel) leave the sets header and open at the top of the right rail, from its gear.
- The right rail's gear no longer opens design. In a run it shows the open tool's settings at the top of the rail; in sets, the batch settings. The gear is lit while they're open.

What we saw: in run view the sweep sits in the nav bar with the ellipsis left of it, and the gear shows the settings above the steps. In sets mode the gear shows the batch settings. No page errors.

Keep. Open: the run's settings are the tool's config, and they're editable in the rail, as in design.
