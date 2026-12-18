# 52 — Unreadable marks count toward the re-read

- The re-read check (retry_unclear) counts a `?` standing in for a character inside a word or number (89?A2, D?K, V?x), as well as `[unclear …]` lines. A `?` that ends a sentence is not counted.
- The prompt change (ask for `?` marks in place, don't guess) is not part of this commit: it is to be saved as a new version in the prompt editor.
