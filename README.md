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
2. **compress**: pages (photos, scans) become smaller pages
3. **transcribe**: pages become text, read by a model
4. **extract**: text becomes a graph

## Start

```bash
uv sync
export OPENAI_API_KEY=...            # or ANTHROPIC_API_KEY for claude models
uv run play run examples/bike.txt
uv run play run examples/receipt.jpg   # a photo: all four steps
uv run play run examples/bike.txt --view full --reasoning high
uv run play runs                     # every run, newest first
uv run play show last                # a run again
uv run play delete --all             # start fresh
uv run play studio                   # look at runs in your browser
uv run play run --from-run <run> --from-step extract --reasoning high   # rerun from a step
uv run play prompt --addon only-these-keys        # see what would be sent
uv run play prompt --addon only-these-keys --save-as-base strict   # keep it as a new base
```

## Keys

The studio's **+ New run** calls the models with the keys in the environment it was started in.
Copy `.env.example` to `.env`, fill in the keys, then start the studio with them:

```bash
set -a; source .env; set +a
uv run play studio
```

The page only shows whether each key is set. `.env` is ignored by git.

## Where things are

```
prompts/<step>/base/      the stable part of a prompt (extract, transcribe)
prompts/<step>/addons/    pieces to try on top
src/play/graph.py         nodes and edges
src/play/pages.py         a page: one image of a sample
src/play/settings.py      settings, step by step
src/play/tools/           one file per step
src/play/runs.py          runs: run the steps, save the folder, list, delete
src/play/studio/          the studio: a small server and one page
src/play/ask/             asking a model (OpenAI or Anthropic)
src/play/cli.py           the play command
src/play/game/            the game: its parts, rounds and reports
games/                    games, services, players and answer keys
docs/                     the guides: studio, play, policies, names, the game
examples/                 invented samples, safe to share
work/runs/                one folder per run (ignored by git)
work/rounds/              one folder per round of a game (ignored by git)
```

Words are defined in [names.md](docs/names.md). The guides are in [docs/](docs/).
