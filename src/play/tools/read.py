"""Step 1, read: a sample file becomes text, or pages (images), or both are possible later.

.txt .md                 text
.jpg .jpeg .png .webp    one page: the photo itself
.pdf                     its text, if it has a text layer; if not (a scan), one page per sheet
"""

import io
from dataclasses import dataclass, field
from pathlib import Path

from play.pages import Page

TEXT_FILES = {".txt", ".md"}
IMAGE_FILES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
PDF_SCALE = 2
"""Scanned PDF sheets are drawn at 2x (about 144 dots per inch)."""
ENOUGH_TEXT = 20
"""A PDF whose text layer has fewer letters than this on every sheet is treated as a scan."""


@dataclass
class Read:
    text: str | None = None
    pages: list[Page] = field(default_factory=list)


def read(path: Path) -> Read:
    suffix = path.suffix.lower()
    if suffix in TEXT_FILES:
        return Read(text=path.read_text().strip())
    if suffix in IMAGE_FILES:
        name = "page-1" + (".jpg" if suffix == ".jpeg" else suffix)
        return Read(pages=[Page(name, IMAGE_FILES[suffix], path.read_bytes())])
    if suffix == ".pdf":
        return read_pdf(path.read_bytes())
    known = sorted(TEXT_FILES | set(IMAGE_FILES) | {".pdf"})
    raise ValueError(
        f"{path.name}: can't read {suffix or 'files with no extension'} ({', '.join(known)})"
    )


def read_pdf(data: bytes) -> Read:
    from pypdf import PdfReader

    sheets = [p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages]
    if any(len(s.strip()) >= ENOUGH_TEXT for s in sheets):
        return Read(text="\n\n".join(s.strip() for s in sheets).strip())

    import pypdfium2

    pages = []
    for i, sheet in enumerate(pypdfium2.PdfDocument(data), 1):
        buf = io.BytesIO()
        sheet.render(scale=PDF_SCALE).to_pil().save(buf, format="PNG")
        pages.append(Page(f"page-{i}.png", "image/png", buf.getvalue()))
    return Read(pages=pages)
