# 65 — the rail toggle lives in the detail header

Question: the settings gear and the notes toggle sat in a bar that also held the tabs, and the rail pushed that bar. Can the toggle sit in the detail header of the tab it belongs to?

Principle: the main tab bar holds tabs only. Each tab's detail header holds its own controls on the right, and its rail toggle with them. The rail opens below that header, so the header keeps its width.

Smallest change:
- The main tab bar (graph | prompt | call | response) has no controls.
- The graph has its own header under the tab bar: its views (json, drawn, panes) on the left; compact/full, the drawing's switches and the settings gear on the right. It shows only on the graph tab.
- The prompt editor's header (base | add-on | full) keeps its controls on the right, with the notes toggle. The rail now sits below that header instead of beside it.
- The run view's prompt tab is a read-only record, so it has no notes toggle.

What we saw: the main tab bar has no gear, the graph's gear opens the settings rail below the graph header, and the prompt header keeps its full width when the notes rail opens. Lint and tests pass.
