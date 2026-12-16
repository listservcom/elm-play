"""Step 1, read: a sample file becomes text.

Stage 0 reads text files only. Photos and PDFs come in stage 3.
"""

from pathlib import Path

TEXT_FILES = {".txt", ".md"}


def read(path: Path) -> str:
    if path.suffix.lower() not in TEXT_FILES:
        raise ValueError(f"{path.name}: only text files for now ({', '.join(sorted(TEXT_FILES))})")
    return path.read_text().strip()
