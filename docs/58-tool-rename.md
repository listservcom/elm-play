# 58 — step becomes tool

Question: a tool is the thing (read, compress, transcribe, extract) with its own settings and prompt. A step is a tool used in a run's sequence. Can the code say "tool" where it means the thing, and keep "step" where order matters?

Smallest change: rename `steps` to `tools` in the code and the studio where it names the thing. Keep "step" where it names position in a run: `--from-step`, "run from step 3", "the steps before it", the ordered step cards, `summary.steps` (the list of tools that ran, in order).

What we changed:
- `src/play/steps/` moved to `src/play/tools/` (git mv).
- `STEPS` → `TOOLS`, `PROMPT_STEPS` → `PROMPT_TOOLS`, `STEP_SECTIONS` → `TOOL_SECTIONS`.
- Prompt folders and functions take `tool`; the CLI prompt command takes `--tool`.
- Studio classes and data attributes say `tool` (`.tool`, `data-tool`).

What we saw: lint and tests pass. Browser checks pass (settings rail, prompt editor, runs view, viewer). One run through the fake model ran read, compress, transcribe, extract in order and recorded `prompts_used`.

Keep: the sequence words above, and the summary's `steps` field.

No backfilling: old run data keeps its old names, and runs are erased often.
