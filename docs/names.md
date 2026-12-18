# Names

The core words we use, and what each one means here. Use them exactly. A new core concept gets
its name here before it gets code; small actions and details don't need one. When a word changes,
change it here first.

## What goes in

| Word | Means |
| --- | --- |
| sample | a file we put in: a text, a photo, a PDF |
| page | one image of a sample: a photo, or one sheet of a scanned PDF |

## The steps

| Word | Means |
| --- | --- |
| tool | one thing that can be done to a sample, with its own settings and prompt |
| step | a tool at its place in a run: "run from step 3" |
| read | step 1: a file becomes text, or pages |
| compress | step 2: pages become smaller pages, to cost less to send |
| transcribe | step 3: pages become text, by asking a model to read them |
| extract | step 4: text becomes a graph, by asking a model |

## Asking a model

| Word | Means |
| --- | --- |
| model | the AI model we ask, like gpt-6-luna or claude-sonnet-5-5 |
| reasoning | how hard the model thinks first: none, low, medium, high |
| prompt | the instructions sent to the model: a base plus an add-on (or none), in `prompts/<tool>/` |
| base | the stable part of a prompt |
| add-on | one small piece on top of a base, chosen per run (or none) |
| variant | one version of a base or an add-on: a file, with a stable id and a note |
| call | one question to a model and its answer: what we sent, what came back |

## What comes out

| Word | Means |
| --- | --- |
| graph | nodes and edges |
| node | one thing in a graph: an id (n1, n2, ...) and a label |
| edge | a connection from one node to another: id (e1, ...), source (s), target (t) |
| extras | keys the model added that our graph doesn't have yet |
| problem | something in a graph that looks wrong, like an edge to a missing node |

## Runs

| Word | Means |
| --- | --- |
| settings | what you choose for a run, step by step: sizes; model, reasoning, base, add-on |
| run | one pass of the steps over one sample, saved as a folder in `work/runs/` |
| summary | a run at a glance: settings, counts, problems, error (`summary.json`) |
| log | the saved events of a run or batch: what started, each call, anything wrong |
| batch | some samples run several times with one settings choice, kept in `work/batches/`; a round plays one per player |
| work | the folder for everything runs make; git ignores it; delete it to start fresh |

## The game

How we learn what works, in [game.md](game.md). What we design is kept in `games/`; what a round
makes is kept in `work/rounds/`.

| Word | Means |
| --- | --- |
| game | a goal, its services, its samples, its players and a judge: `games/<name>.json` |
| service | something we might do for the person, like reminders or money flow |
| need | one thing a service must know to work, as a plain question |
| level | how specific a need is: record (what kind of record), kind (like a transaction), type (like a receipt). Each opens the next: a player unlocks a level at half its points, once the level before is unlocked |
| answer key | a sample's right answer to each need, in plain words: `games/answers/<sample>.json` |
| player | a named, versioned setup: settings, plus what it is told up front. A played version is never changed |
| round | every player of a game plays every sample a few times |
| turn | one player, one sample, one try: one run |
| judge | who decides how a turn did: a model judge from `games/judges/`, an agent such as Claude, or you |
| verdict | a judge's decision on one turn: each need met, half met or missed, a note, and the ids it used |
| stat | one measure of how a player did in a round, by one judge: insight, focus, steadiness, range, thrift |
| score | a player's stats as one number, 0 to 100: their weighted average, with the game's weights |
| finding | something we learned that repeats across rounds or kinds of sample. Noticed ones are counted from the verdicts; the ones we keep are in `games/learned.md`; a kept one can be promoted into an extract add-on |
