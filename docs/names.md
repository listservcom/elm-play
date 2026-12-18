# Names

The words we use, and what each one means here. If a word isn't on this list, we don't use it
in code yet. When a word changes, change it here first.

| Word | Means |
| --- | --- |
| sample | a file we put in: a text, a photo, a PDF |
| tool | one thing that can be done to a sample, with its own settings and prompt: read, compress, transcribe, extract |
| step | a tool used in a run's sequence, at its place in that sequence: "run from step 3", "the step before" |
| read | step 1: a file becomes text, or pages |
| page | one image of a sample: a photo, or one sheet of a scanned PDF |
| compress | step 2: pages become smaller pages, to cost less to send |
| transcribe | step 3: pages become text, by asking a model to read them |
| extract | step 4: text becomes a graph, by asking a model |
| run | one pass of the steps over one sample, saved as a folder in `work/runs/` |
| summary | a run at a glance: settings, counts, problems, error (`summary.json`) |
| settings | what you choose for a run, step by step: size and quality; model, reasoning, base, add-on |
| model | the AI model we ask, like gpt-6-luna or claude-sonnet-5-5 |
| reasoning | how hard the model thinks first: none, low, medium, high |
| prompt | the instructions sent to the model: a base plus an add-on (or none) |
| section | a named part of a prompt's storage: `prompts/<step>/<section>/`, with an index and one file per variant |
| variant | one prompt text in a section: a file `<name>.md`, listed in the section's `index.json` |
| variant id | a stable id for a variant (`v_` plus hex), kept when the variant is renamed; references use it |
| variant note | free text about a variant, kept in its index entry |
| prompts used | the variant id and name of each base and add-on a run used, per step: `prompts_used` in `summary.json` |
| base | the stable part of a prompt: the `base` section |
| add-on | the one small piece on top of a base, chosen per run (or none): a variant in the `addon` section |
| call | one question to a model and its answer: what we sent, what came back |
| graph | nodes and edges |
| node | one thing in a graph; just an id for now (n1, n2, ...) |
| edge | a connection from one node to another: id (e1, ...), source (s), target (t) |
| compact / full | two views of a graph: short keys (s, t) or clear names (source, target) |
| extras | keys the model added that our graph doesn't have yet |
| problem | something in a graph that looks wrong, like an edge to a missing node |
| work | the folder for everything runs make; git ignores it; delete it to start fresh |
| studio | the page in your browser for looking at runs (`play studio`) |
| doc | a file in `docs/` that says how things are now: the studio, the backend, the policies, the words |
| set | a named group of samples, kept in `work/sets/` |
| batch | one run of a set: its samples, one settings choice, its history kept in `work/batches/` |
| service | something we might do for the person, like reminders or money flow; see [game.md](game.md) |
| need | one thing a service must know to work |
| distance | how many of a service's needs a graph can't answer |
| move | one change, one run, one look, in the game |
| log | the saved events of a run or batch: what started, each call, anything wrong |
| batch limit | how many model calls a batch may have in flight at once, across all its samples |
