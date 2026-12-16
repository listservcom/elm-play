# Stage 4a: running from the studio

**Question.** Can we start a run from the page, and watch the steps go in order?

**Smallest change.** The studio has a **+ New run** button. It opens a form: a sample (pick one
or upload), then the settings for shrink, transcribe and extract. Run starts the steps in the
background, in order, and the run opens as it goes. Each step lights up when it finishes; a
step that is going shows "running…". The page shows whether each key is set, never its value.

Keys are read from the environment the studio was started in, so start it with your `.env`:

    set -a; source .env; set +a
    uv run play studio

**Try.** Run `examples/receipt.jpg`, then run it again with extract reasoning set to high.
Compare the two in the list.

**Watch for.** Does watching the steps help you see where time goes? Do you want to change a
prompt from the form? (Not yet: prompts are still edited in files.)

**Not yet.** Running from a later step with an earlier run's outputs (Stage 4b). Editing
prompts in the page. Comparing two runs side by side.

**Saw.** (fill in)

**Keep or undo.** (fill in)
