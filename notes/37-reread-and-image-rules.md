# 37 · Read again when unclear, and send images only when needed

Two settings decide the extra work:

- **transcribe · re-read** (`retry_unclear`, default off): when the first reading has at least this many
  `[unclear` lines, the whole sample is transcribed again from its original pages (the read step's output).
  The clean reading becomes the text; the first one is kept as `first.txt`, and `summary.reread` is set.
  A failed re-read keeps the first reading and adds a problem.
- **extract · pages** (`images`, default always): `always` sends the pages the text came from; `when unclear`
  sends them only if the transcript still has unclear lines; `text only` sends none. The `--no-images` option
  now means `never`.

The transcription prompt asks for `[unclear: what it seems to be]` on its own line where text can't be read.

Not yet: the re-read works on the whole sample, not on single pages, and the digests don't show re-reads yet.
