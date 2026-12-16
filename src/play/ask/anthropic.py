"""Sending to Anthropic (Messages API). Reasoning is set with the effort setting."""

from anthropic import Anthropic

MAX_TOKENS = 16000


def send(model: str, instructions: str, text: str, reasoning: str) -> tuple[str, int, int]:
    """Returns the answer text, input tokens and output tokens."""
    kwargs = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": instructions,
        "messages": [{"role": "user", "content": text}],
    }
    if reasoning != "none":
        kwargs["output_config"] = {"effort": reasoning}
    response = Anthropic().messages.create(**kwargs)
    if response.stop_reason == "max_tokens":
        raise RuntimeError(f"the answer was cut off at {MAX_TOKENS} tokens")
    answer = "".join(b.text for b in response.content if b.type == "text")
    return answer, response.usage.input_tokens, response.usage.output_tokens
