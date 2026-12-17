"""Settings: what you choose for a run, step by step. Each one can be changed on every run.

{
  "compress":     {"longest_side": 1600, "compression": 15},
  "transcribe": {"model": "gpt-6-luna", "reasoning": "low", "base": "plain", "addon": None},
  "extract":    {"model": "gpt-6-luna", "reasoning": "low", "base": "graph-this-document",
                 "addon": None, "images": "always"}
}
"""

from typing import Literal

from pydantic import BaseModel, Field

Reasoning = Literal["none", "low", "medium", "high"]


class Compress(BaseModel):
    longest_side: int = 1600
    """Pages are scaled down until their longest side is at most this many pixels. 0 keeps the original size."""
    compression: int = Field(default=15, ge=0, le=90, multiple_of=5)
    """How much to squeeze the JPEG, 0 to 90 percent in steps of 5. More is smaller and blurrier."""


class AskSettings(BaseModel):
    """Settings for a step that asks a model."""

    model: str = "gpt-6-luna"
    """Which model to ask. Names starting with 'claude' go to Anthropic, the rest to OpenAI."""
    reasoning: Reasoning = "low"
    """How hard the model thinks before answering."""
    temperature: float | None = Field(default=0, ge=0, le=2)
    """How much the answer varies. None leaves it out. Only sent to OpenAI models, and only with reasoning
    'none': reasoning models refuse it, and the newer Claude models reject any value but their default."""
    base: str
    """The stable part of the prompt: prompts/<step>/base/<base>.md"""
    addon: str | None = None
    """The one add-on on top of the base: prompts/<step>/addon/<name>.md. None leaves it out."""


class Transcribe(AskSettings):
    base: str = "plain"
    retry_unclear: int = Field(default=0, ge=0, le=50)
    """Read the sample again at its original size when the first reading has at least this many
    '[unclear' lines. 0 never reads again."""


class Extract(AskSettings):
    base: str = "graph-this-document"
    images: Literal["always", "unclear", "never"] = "always"
    """Which pages go along with the text. always: every sample with pages. unclear: only when the
    transcript still has unclear lines. never: text only."""


class Settings(BaseModel):
    compress: Compress = Compress()
    transcribe: Transcribe = Transcribe()
    extract: Extract = Extract()
