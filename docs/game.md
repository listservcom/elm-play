# The game

How we learn to turn a person's documents into something useful to them. This is for fun and
learning. Being wrong costs nothing, so we try things, look, and keep what works.

## The aim

The documents could be anything from a home file cabinet or an inbox: a passport, a receipt,
a letter, a statement. We start knowing nothing about the person or the document, and we learn
as we go.

We want one way of graphing documents that works well for many things, and that can adapt to
a question the person brings. We don't decide up front how to model the world (things,
relationships, events, processes, evidence). Each of those is a guess, and the game tests it.

## Services

A **service** is something we might do for the person, like:

- **reminders**: what the document is, whose it is, when it expires or is due
- **form filling**: the person's facts a form asks for (name, birth, ids, addresses)
- **holdings**: what they own or hold, coming in and going out: money, belongings, documents,
  and whether a collection is complete
- **money flow**: who paid whom, how much, when, for what
- **timeline**: what happened, when, and who took part
- **find and assemble**: gather what a task needs from many documents
- **ask anything**: a question the person brings that none of the above expected

Each service has a short list of **needs**: what it must know to work. The list of services
grows as ideas come up.

## Playing

What we design is kept in `games/`, in git: the games, the services and their needs, the
players, and each sample's answer key. What a round makes is kept in `work/rounds/`, which git
ignores: delete it to start the results fresh. See [play.md](play.md) for every file.

1. **Set up.** A game names its goal, services, samples and players. A player is a named,
   versioned setup, like `plain-0.0`. All of it can be made and edited in the play view's board
   (or as files). A new player starts from the run view's settings. A player can be edited until
   it has played; then "new version" copies it to the next version, like `plain-0.1`, to change.
   Say why in its note.
2. **Play a round.** Every player plays every sample a few times (3 by default), in the studio's
   play view or with `play round <game>`. What shows up every time is what the model sees; what
   changes is noise, or a sign the prompt is unclear. The board shows each turn's steps as it
   goes, and the right rail shows the tool cards of the turn in view, as the run view does.
   Stop ends a round: turns not yet started don't start, and running ones stop before their next
   step. A round's × in the rounds list clears it, with its tries (runs), verdicts and report.
3. **Judge.** For each turn, mark each need met, half met or missed, and add a note. Or have the
   game's model judge do it: "judge this round" in the rounds tab, or `play judge`. In the
   studio, the rounds tab shows each turn as sentences, a drawing or json, beside its answer key:
   one row per need, with its question, its answer and the three marks. A model judge also says
   what each need short of met is missing, under its row. A need counts for a sample only where its
   answer key has an answer, so a passport isn't scored on money.
4. **Learn.** The learned tab counts what repeats in the verdicts; keep what holds, and promote it
   into a prompt line for the next player (see Learning below).
5. **Read the report.** `play report` writes `work/rounds/<id>/report.md`: the scores, then each
   turn's graph as sentences beside the answer key and the verdict. It's written for you or an
   agent to read.

## Scoring

Each judge's verdicts are scored on their own, so you, a model judge and an agent can be compared.
A need met is worth 10 points, half met 5, missed 0. From the verdicts come five stats, each 0 to 100:

- **insight**: points, as a share of what the judged turns could have earned, counted up the levels:
  kind points count only once record is unlocked, type points only once kind is.
- **focus**: the share of a graph's nodes and edges a model judge said it used. Less noise is better.
- **steadiness**: the share of needs marked the same on every try of a sample.
- **range**: the share of samples where insight is at least half.
- **thrift**: tokens and time, against the cheapest player in the round.

**Levels.** A need's level is record, kind or type, and each opens the next. A player unlocks a level
when it earns at least half that level's points, and the level before it is unlocked too. A level with
no needs to test passes straight through. The board shows each player's tree: unlocked, still to
unlock, or shut until the level before opens. This rewards finding what a document is before what it
says in detail.

**Leash** is the number of words in the player's extract prompt. It is shown, not scored, for now.
A stat with nothing to go on (focus with only your marks, steadiness with one try) is left out. The
score is the stats' weighted average, with the game's weights, which the board can change. Nothing
is stored: changing a weight counts again. The leaderboard shows each player's latest and best
score across a game's rounds, by one judge.

**Judges.** A model judge is a file pair in `games/judges/`: `<judge>.json` with its model,
reasoning and a note, and `<judge>.md` with its prompt. Version it like a player (`plain-0.0`,
`plain-0.1`). It answers with each need's mark, the ids of the nodes and edges it used, a note, and for each
need short of met, what the answer is missing.
Judging again fills in only the turns it has not judged. An agent such as Claude can judge too: read
the report, then write verdict files in the same shape, under its own name
(`work/rounds/<id>/verdicts/<judge>/<player>/<run>.json`).

## Learning

The learned tab, in the play view, is where a game's rounds turn into findings. Its grid has a row
per need and sample, and a column per player: each try is a square, met, half or missed, so a need
that flips from try to try shows as mixed colour. Tabs pick the kind of issue: **flips**, **nobody**,
**only one**, or **all**. The findings of the tab are listed under the grid, with a keep button.

- **Noticed.** Counted from one judge's verdicts across every round of the game, with no model call:
  a need **nobody** meets on any try, a need **only one** player meets, and a need a player **flips**
  on from try to try. Those seen on more samples come first. Nothing noticed is stored.
- **Kept.** "keep" writes a finding to `games/learned.md`, one line each. Write your own there too,
  in plain words. × takes one out.
- **Promote.** A kept finding becomes a prompt line: write the line, name the add-on, pick a player.
  That makes an extract add-on in `prompts/extract/addon/`, with the finding as its note, and the
  player's next version, which uses it and joins the game for the next round. A player has one
  add-on, so if it had one, the new add-on is the old one with the line after it. A line that names
  a sample is refused.

## Rules

- **Let the model lead.** Prefer prompt lines that let the model propose structure over lines
  that dictate it. The extras it adds are a learning signal.
- **Never name the sample.** No prompt line is about passports or receipts. If a change only
  helps one kind of document, it isn't a rule yet.
- **Try more than one kind of document.** Check a change on a sample unlike the last one.
- **General and focused passes.** A general pass uses the same prompt for every document. A
  focused pass asks for what one service needs. The gap between them shows what the general
  pass is missing.
- **A played version is never changed.** A change is the next version, so every round stays
  true to what played.
- **Distill what repeats.** When a pattern shows up across runs and kinds of document, name it
  in [names.md](names.md) and move it into the prompt. A template for one kind of document
  comes late, and only if it earns its place.

## Samples

Invented samples live in `examples/`. You or Claude can add more, of new kinds, as rounds need
them.

## Log

One line per round: the players, what changed, what we saw.

| Round | Sample | Change | Result |
| --- | --- | --- | --- |
| 0 | passport ×3 | the extract prompt as it is (`0.0`) | reminders 0; form filling 0 (the name is one node, not split); holdings mostly (holds in 2 of 3 runs, issued to in the third); timeline partly (dates only as attribute nodes, no events). Stable: the facts and the passport hub. Varies: whether the attribute name is in the node or the edge, the passport number as its own node or part of the passport, predicate wording, date format |
