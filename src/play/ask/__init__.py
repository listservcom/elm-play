"""Ask a model: send instructions, text and any pages, and get an answer back.

One function, whichever company runs the model. The model's name picks the company.
Keys come from the environment: OPENAI_API_KEY, ANTHROPIC_API_KEY.
"""

import time

from pydantic import BaseModel

from play.pages import Page


class Call(BaseModel):
    """One question to a model and its answer: what we sent and what came back."""

    model: str
    reasoning: str
    instructions: str
    text: str
    images: list[str] = []
    """The pages sent with the text, by file name."""
    answer: str = ""
    error: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    seconds: float = 0.0
    request: dict = {}
    """What was asked, as sent: the instructions and text, and the names of the pages (not their data)."""
    response: dict = {}
    """What the service sent back, as it came: the whole response object."""


def company(model: str) -> str:
    return "anthropic" if model.startswith("claude") else "openai"


def applied_temperature(model: str, reasoning: str, temperature: float | None) -> float | None:
    """The temperature that is really sent, or None when it is left out. OpenAI reasoning models refuse
    it (so it goes only with reasoning 'none'), and the newer Claude models reject non-default values."""
    return temperature if company(model) == "openai" and reasoning == "none" else None


def ask(
    model: str,
    instructions: str,
    text: str,
    reasoning: str = "low",
    pages: list[Page] | None = None,
    json: bool = True,
    temperature: float | None = None,
) -> Call:
    """Ask the model. json=True asks for one JSON object. Never raises: a failure comes back
    as a Call with an error."""
    pages = pages or []
    temperature = applied_temperature(model, reasoning, temperature)
    call = Call(
        model=model,
        reasoning=reasoning,
        instructions=instructions,
        text=text,
        images=[p.name for p in pages],
    )
    call.request = {
        "model": model,
        "reasoning": reasoning,
        "temperature": temperature,
        "json": json,
        "instructions": instructions,
        "text": text,
        "images": call.images,
    }
    start = time.monotonic()
    try:
        if company(model) == "anthropic":
            from .anthropic import send
        else:
            from .openai import send
        extra = {"temperature": temperature} if company(model) == "openai" else {}
        call.answer, call.input_tokens, call.output_tokens, call.response = send(
            model, instructions, text, reasoning, pages, json, **extra
        )
    except Exception as e:  # any failure is shown, not hidden
        call.error = f"{type(e).__name__}: {e}"
    call.seconds = round(time.monotonic() - start, 2)
    return call
