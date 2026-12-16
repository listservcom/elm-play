"""Step 3, transcribe: pages become text, by asking a model to read them (OCR).

The model answers in plain text, not JSON: just what the pages say.
"""

from pydantic import BaseModel

from play import prompts
from play.ask import Call, ask
from play.pages import Page
from play.settings import Transcribe


class Transcribed(BaseModel):
    call: Call
    text: str | None = None
    error: str = ""


def unclear_count(text: str | None) -> int:
    """How many lines the model marked as unclear: lines like '[unclear: smudge over the total]'."""
    return sum(1 for line in (text or "").splitlines() if line.strip().startswith("[unclear"))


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
