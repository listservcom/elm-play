"""Sending to OpenAI (Responses API)."""

from openai import OpenAI


def send(model: str, instructions: str, text: str, reasoning: str) -> tuple[str, int, int]:
    """Returns the answer text, input tokens and output tokens."""
    kwargs = {
        "model": model,
        "instructions": instructions,
        # OpenAI's JSON mode needs the word "json" somewhere in the input.
        "input": text + "\n\nAnswer with one json object.",
        "text": {"format": {"type": "json_object"}},
    }
    if reasoning != "none":
        kwargs["reasoning"] = {"effort": reasoning}
    response = OpenAI().responses.create(**kwargs)
    if response.status != "completed":
        raise RuntimeError(f"the answer was not completed ({response.status})")
    usage = response.usage
    return response.output_text, usage.input_tokens, usage.output_tokens
