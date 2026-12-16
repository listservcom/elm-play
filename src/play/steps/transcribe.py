"""Step 3, transcribe: pages become text, by asking a model to read them (OCR).

The model answers in plain text, not JSON: just what the pages say.
"""

import re

from pydantic import BaseModel

from play import prompts
from play.ask import Call, ask
from play.pages import Page
from play.settings import Transcribe


class Transcribed(BaseModel):
    call: Call
    text: str | None = None
    error: str = ""


# a question mark inside a word or number, where a character could not be read: 89?A2, D?K, V?x.
# A question mark at the end of a sentence (followed by a space or the end of the line) is not counted.
INLINE_UNCLEAR = re.compile(
    r"[A-Za-z0-9]\?(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])\?(?=[A-Za-z0-9])|(?<=\s)\?(?=[A-Za-z0-9])"
)


def unclear_count(text: str | None) -> int:
    """How many places the model could not read: lines like '[unclear: smudge over the total]',
    and question marks standing in for a character inside a word or number (89?A2)."""
    lines = (text or "").splitlines()
    marked = sum(1 for line in lines if line.strip().startswith("[unclear"))
    inline = sum(
        len(INLINE_UNCLEAR.findall(line))
        for line in lines
        if not line.strip().startswith("[unclear")
    )
    return marked + inline


def transcribe(pages: list[Page], settings: Transcribe, ask=ask) -> Transcribed:
    instructions = prompts.compose("transcribe", settings.base, settings.addons)
    n = len(pages)
    text = f"Transcribe the {'page' if n == 1 else f'{n} pages'} attached."
    call = ask(
        settings.model,
        instructions,
        text,
        settings.reasoning,
        pages,
        json=False,
        temperature=settings.temperature,
    )
    if call.error:
        return Transcribed(call=call, error=call.error)
    if not call.answer.strip():
        return Transcribed(call=call, error="the model sent back no text")
    return Transcribed(call=call, text=call.answer.strip())
