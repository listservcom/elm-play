# elm-play

A place to learn how to turn samples (a text, a photo, a PDF) into a graph, one small step at a
time. We start with the smallest graph there is and grow it only when a sample shows we need to.

```json
{
  "nodes": [{"id": "n1"}, {"id": "n2"}],
  "edges": [{"id": "e1", "s": "n1", "t": "n2"}]
}
```

## The steps

1. **read**: a file becomes text
2. **shrink**: page images become smaller images (later)
3. **transcribe**: images become text (later)
4. **extract**: text becomes a graph

## Start

```bash
uv sync
export OPENAI_API_KEY=...            # or ANTHROPIC_API_KEY for claude models
uv run play run examples/bike.txt
uv run play run examples/bike.txt --view full --reasoning high
uv run play runs                     # every run, newest first
uv run play show last                # a run again
uv run play delete --all             # start fresh
uv run play studio                   # look at runs in your browser
uv run play prompt --addon only-these-keys        # see what would be sent
uv run play prompt --addon only-these-keys --save-as-base strict   # keep it as a new base
```

## Where things are

```
prompts/extract/base/     the stable part of the prompt
prompts/extract/addons/   pieces to try on top
src/play/graph.py         nodes and edges
src/play/steps/           one file per step
src/play/runs.py          runs: run the steps, save the folder, list, delete
src/play/studio/          the studio: a small server and one page
src/play/ask/             asking a model (OpenAI or Anthropic)
src/play/cli.py           the play command
notes/                    one note per stage: what we tried and saw
examples/                 invented samples, safe to share
work/runs/                one folder per run (ignored by git)
```

Words are defined in [NAMES.md](NAMES.md). Stages are in [notes/](notes/).
