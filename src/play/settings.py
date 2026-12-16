"""Settings: what you choose for a run. Each one can be changed on every run."""

from typing import Literal

from pydantic import BaseModel

Reasoning = Literal["none", "low", "medium", "high"]


class Settings(BaseModel):
    model: str = "gpt-6-luna"
    """Which model to ask. Names starting with 'claude' go to Anthropic, the rest to OpenAI."""
    reasoning: Reasoning = "low"
    """How hard the model thinks before answering."""
    base: str = "graph-this-document"
    """The stable part of the extract prompt: prompts/extract/base/<base>.md"""
    addons: list[str] = []
    """Add-ons tried on top of the base, in order: prompts/extract/addons/<name>.md"""
