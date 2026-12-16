"""A pretend model, so tests never call a real one."""

import io

from PIL import Image, ImageDraw

from play.ask import Call

GRAPH = '{"nodes": [{"id": "n1", "label": "Maya", "kind": "person"}, {"id": "n2"}], "edges": [{"id": "e1", "s": "n1", "t": "n3"}]}'
TRANSCRIPT = "CORNER CYCLES\nTire repair  $12.00"


def fake(answer=GRAPH, error="", transcript=TRANSCRIPT):
    """A stand-in for play.ask.ask. Transcribe calls (json=False) get the transcript."""

    def ask(model, instructions, text, reasoning="low", pages=None, json=True, temperature=None):
        return Call(
            model=model,
            reasoning=reasoning,
            instructions=instructions,
            text=text,
            images=[p.name for p in pages or []],
            answer=answer if json else transcript,
            error=error,
            input_tokens=10,
            output_tokens=5,
            seconds=1.0,
            request={"model": model, "text": text, "temperature": temperature},
            response={"fake": True, "answer": answer if json else transcript},
        )

    return ask


def photo(path, size=(3000, 2000)):
    """Write an invented photo with some text on it."""
    im = Image.new("RGB", size, "white")
    ImageDraw.Draw(im).text((100, 100), "CORNER CYCLES", fill="black")
    im.save(path)
    return path


def blank_pdf(path):
    """Write a PDF with one empty sheet: no text layer, like a scan."""
    buf = io.BytesIO()
    Image.new("RGB", (850, 1100), "white").save(buf, "PDF")
    path.write_bytes(buf.getvalue())
    return path
