# 74 — the batch limit counts model calls, not samples

Question: the batch's parallel number should limit the model calls across the whole batch. Samples should keep working on their local steps (read, compress) in the meantime.

Smallest change:
- A batch gates each model call through one semaphore, sized by the batch's concurrency (1 to 4). Samples share the gate.
- Samples run in a pool of 8, so they progress through their local steps while calls wait for the gate.
- `set`, `batch` and `log` are now in `NAMES.md`, along with `batch limit`.

What we saw: a test with two samples and a limit of 2 holds at most two calls in flight. Without the gate it fails (four in flight). Lint and tests pass.

Not done yet: the left rail with samples and sets, the set builder, the batch's workspace, and saving and filtering logs.
