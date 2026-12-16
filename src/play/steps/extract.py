"""Step 4, extract: text becomes a graph.

The prompt is the base plus any add-ons from the settings. The model answers with JSON in the
graph's short keys; we read it into a Graph. If anything fails, the reason is in `error`.
"""

from pydantic import BaseModel

from play import prompts
from play.ask import Call, ask
from play.graph import Graph, read_graph
from play.settings import Settings


class Extracted(BaseModel):
    call: Call
    graph: Graph | None = None
    error: str = ""


def extract(text: str, settings: Settings, ask=ask) -> Extracted:
    instructions = prompts.compose("extract", settings.base, settings.addons)
    call = ask(settings.model, instructions, f"The document:\n\n{text}", settings.reasoning)
    if call.error:
        return Extracted(call=call, error=call.error)
    try:
        return Extracted(call=call, graph=read_graph(call.answer))
    except Exception as e:
        return Extracted(call=call, error=f"could not read a graph from the answer: {e}")
