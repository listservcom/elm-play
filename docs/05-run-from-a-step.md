# Stage 4b: run from a step

**Question.** Can we test a change to extract (a prompt, reasoning, a model) without paying
again for the steps before it, and see that the comparison is fair?

**Smallest change.** Any run can start from an earlier run. Pick the run and the step to start
at (shrink, transcribe or extract). The steps before it are copied from that run, with the
settings they ran with. Only the steps from there on are run again, so the calls cost what
those steps cost.

- In the studio: **+ New run**, then **Start from**: pick the run and the step.
- On the command line: `play run --from-run <run> --from-step extract --reasoning high`.

The new run's summary lists which steps were reused, and the page says so.

**Try.** Run `examples/receipt.jpg`. Then start from it at extract, with reasoning high, then
with a different base prompt. Check that the transcribe step was never asked again.

**Watch for.** Does the copy look fair: same text, same pages? Is it clear which settings each
step ran with? Would you want to start from a step of a run whose sample was a text file?
That's refused, and the message says why.

**Not yet.** Comparing two runs side by side. Editing prompts in the page.

**Saw.** (fill in)

**Keep or undo.** (fill in)
