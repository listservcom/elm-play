# Stage 3: pages (photos and scans)

**Question.** What do the image steps change? How small can a page get before reading it
goes wrong? Does extract do better with the page as well as the text?

**Smallest change.** Two new steps run when a sample is a photo or a scanned PDF:

- **shrink**: each page is turned upright, scaled until its longest side fits (1600 px), and
  saved as a JPEG (quality 85).
- **transcribe**: a model reads the shrunk pages and sends back plain text (prompt:
  `prompts/transcribe/base/plain.md`).

Then extract gets that text, and the shrunk pages too unless you say `--no-images`.
A PDF with real text skips both steps, like a text file. Settings are now kept per step.

**Try.**

    play run examples/receipt.jpg
    play run examples/receipt.jpg --longest-side 600 --quality 40
    play run examples/receipt.jpg --no-images
    play run examples/receipt.jpg --transcribe-model claude-haiku-5-5
    play prompt --step transcribe

In the studio: shrink shows before and after with sizes; transcribe shows the page beside the
text that came back.

**Watch for.** At what size does transcribe start making mistakes? Does `--no-images` change
the graph? Which costs more tokens: transcribe or extract?

**Saw.** (fill in)

**Keep or undo.** (fill in)
