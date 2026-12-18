"""Sending to Anthropic (Messages API). Reasoning is set with the effort setting."""

import base64

from anthropic import Anthropic

from play.pages import Page

# a call that hangs fails after this many seconds, instead of waiting forever,
# and is tried once more: at most about 6 minutes in all
TIMEOUT_S = 180
RETRIES = 1

MAX_TOKENS = 16000


def send(
    model: str, instructions: str, text: str, reasoning: str, pages: list[Page], json: bool
) -> tuple[str, int, int, dict]:
    """Returns the answer text, input tokens, output tokens and the whole response."""
    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": p.media_type,
                "data": base64.b64encode(p.data).decode(),
            },
        }
        for p in pages
    ]
    content.append({"type": "text", "text": text})
    kwargs = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": instructions,
        "messages": [{"role": "user", "content": content}],
    }
    if reasoning != "none":
        kwargs["output_config"] = {"effort": reasoning}
    response = Anthropic(timeout=TIMEOUT_S, max_retries=RETRIES).messages.create(**kwargs)
    if response.stop_reason == "max_tokens":
        raise RuntimeError(f"the answer was cut off at {MAX_TOKENS} tokens")
    answer = "".join(b.text for b in response.content if b.type == "text")
    return (
        answer,
        response.usage.input_tokens,
        response.usage.output_tokens,
        response.model_dump(mode="json"),
    )
