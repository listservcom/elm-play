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

## Distance

The **distance** for a service is how many of its needs the graph can't answer. A service
only counts where the document is relevant: a passport says nothing about money flow, and
that's fine. Distance is the whole score. We don't keep other metrics for now.

## Moves

A **move** is one change, one run, one look:

1. Change one thing: a prompt line, a setting, or how we read the output. Make it a variant,
   and say why in its note.
2. Run it. For a new setup, run it 3 times on the same sample: what shows up every time is
   what the model sees; what changes is noise, or a sign the prompt is unclear.
3. Score each relevant service's distance, and compare with the last move.

The next move is the one that closes the most distance, across the most services, for the
least change.

## Rules

- **Let the model lead.** Prefer prompt lines that let the model propose structure over lines
  that dictate it. The extras it adds are a learning signal.
- **Never name the sample.** No prompt line is about passports or receipts. If a change only
  helps one kind of document, it isn't a rule yet.
- **Try more than one kind of document.** Check a change on a sample unlike the last one.
- **General and focused passes.** A general pass uses the same prompt for every document. A
  focused pass asks for what one service needs. The gap between them shows what the general
  pass is missing.
- **Distill what repeats.** When a pattern shows up across runs and kinds of document, name it
  in [names.md](names.md) and move it into the prompt. A template for one kind of document
  comes late, and only if it earns its place.

## Samples

Invented samples live in `examples/`. You or Claude can add more, of new kinds, as moves need
them.

## Log

One line per move: the run, the change, what the distance did.

| Move | Sample | Change | Result |
| --- | --- | --- | --- |
| 0 | passport | the extract prompt as it is (`0.0`) | reminders 0, form filling 0; holdings and timeline partly (holding and events show only as attributes) |
