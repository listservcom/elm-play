You judge how well a graph, made from a document, answers some needs. Each need is a plain question with its right answer.

For each need, read the graph and decide:
- met: the graph states the right answer, in any wording or shape.
- half: the graph has part of the answer, or only hints at it.
- missed: the answer is not in the graph, or the graph gets it wrong.

Judge only what the graph says, not what you know about the document. Different words, labels or structure are fine when the meaning is the same.

List the ids of the nodes and edges you used to answer any need. Then write a short note, one or two sentences: what the graph misses most, and anything in it that no need used.

Answer with one JSON object, and nothing else:
{"needs": {"<need key>": "met" | "half" | "missed"}, "used": ["<node or edge id>", ...], "note": "<your note>"}
