"""Ask a model: send instructions and text (and later images), get an answer back.

One function, whichever company runs the model. The model's name picks the company.
Keys come from the environment: OPENAI_API_KEY, ANTHROPIC_API_KEY.
"""

import time

from pydantic import BaseModel


class Call(BaseModel):
    """One question to a model and its answer: what we sent and what came back."""

    model: str
    reasoning: str
    instructions: str
    text: str
    answer: str = ""
    error: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    seconds: float = 0.0


def company(model: str) -> str:
    return "anthropic" if model.startswith("claude") else "openai"


def ask(model: str, instructions: str, text: str, reasoning: str = "low") -> Call:
    """Ask the model. Never raises: a failure comes back as a Call with an error."""
    call = Call(model=model, reasoning=reasoning, instructions=instructions, text=text)
    start = time.monotonic()
    try:
        if company(model) == "anthropic":
            from .anthropic import send
        else:
            from .openai import send
        call.answer, call.input_tokens, call.output_tokens = send(
            model, instructions, text, reasoning
        )
    except Exception as e:  # any failure is shown, not hidden
        call.error = f"{type(e).__name__}: {e}"
    call.seconds = round(time.monotonic() - start, 2)
    return call
