"""Step 4, extract: text becomes a graph.

The prompt is the base plus any add-ons from the settings. The model answers with JSON in the
graph's short keys; we read it into a Graph. If anything fails, the reason is in `error`.
"""

from pydantic import BaseModel

from play import prompts
from play.ask import Call, ask
from play.graph import Graph, read_graph
from play.pages import Page
from play.settings import Extract


class Extracted(BaseModel):
    call: Call
    graph: Graph | None = None
    error: str = ""


def extract(text: str, settings: Extract, pages: list[Page] | None = None, ask=ask) -> Extracted:
    """pages: the shrunk pages, sent along when settings.send_images is on."""
    instructions = prompts.compose("extract", settings.base, settings.addons)
    sent = pages if (pages and settings.send_images) else []
    message = f"The document:\n\n{text}"
    if sent:
        message += "\n\nThe document's pages are attached; the text above was read from them."
    call = ask(
        settings.model,
        instructions,
        message,
        settings.reasoning,
        sent,
        temperature=settings.temperature,
    )
    if call.error:
        return Extracted(call=call, error=call.error)
    try:
        return Extracted(call=call, graph=read_graph(call.answer))
    except Exception as e:
        return Extracted(call=call, error=f"could not read a graph from the answer: {e}")
