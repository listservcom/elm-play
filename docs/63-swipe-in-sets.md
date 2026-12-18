# 63 — swipe on the sets list

Question: the sets list still moved files with taps. Can its cards use the same swipe?

Smallest change: file cards in the sets view are swipeable. A right swipe adds a file to the set. A left swipe on a card in the set removes it. Cards are now divs, not buttons, because the swipe ignores buttons. The click that follows a swipe does nothing.

What we saw: a right swipe put a file into a new set, and a left swipe took it out again. Lint and tests pass. The test set was deleted afterwards.

Not done: the set list popup rows. Their buttons swallow pointer input, so a swipe would need a handle on the row's padding first.
