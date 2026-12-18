"""Sending to OpenAI (Responses API)."""

import base64

from openai import OpenAI

from play.pages import Page

# a call that hangs fails after this many seconds, instead of waiting forever,
# and is tried once more: at most about 6 minutes in all
TIMEOUT_S = 180
RETRIES = 1


def send(
    model: str,
    instructions: str,
    text: str,
    reasoning: str,
    pages: list[Page],
    json: bool,
    temperature: float | None = None,
) -> tuple[str, int, int, dict]:
    """Returns the answer text, input tokens, output tokens and the whole response."""
    if json:
        text += "\n\nAnswer with one json object."  # OpenAI's JSON mode needs the word "json"
    content = [{"type": "input_text", "text": text}]
    for p in pages:
        data = base64.b64encode(p.data).decode()
        url = f"data:{p.media_type};base64,{data}"
        content.append({"type": "input_image", "image_url": url, "detail": "high"})
    kwargs = {
        "model": model,
        "instructions": instructions,
        "input": [{"role": "user", "content": content}],
    }
    if json:
        kwargs["text"] = {"format": {"type": "json_object"}}
    if reasoning != "none":
        kwargs["reasoning"] = {"effort": reasoning}
    elif temperature is not None:
        # temperature is only accepted with reasoning switched off, and some models think by default
        # when the setting is left out, so say 'none' outright
        kwargs["reasoning"] = {"effort": "none"}
        kwargs["temperature"] = temperature
    response = OpenAI(timeout=TIMEOUT_S, max_retries=RETRIES).responses.create(**kwargs)
    if response.status != "completed":
        raise RuntimeError(f"the answer was not completed ({response.status})")
    usage = response.usage
    return (
        response.output_text,
        usage.input_tokens,
        usage.output_tokens,
        response.model_dump(mode="json"),
    )
