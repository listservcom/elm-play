from play.ask import Call
from play.settings import Settings
from play.steps.extract import extract


def fake(answer="", error=""):
    def ask(model, instructions, text, reasoning):
        return Call(
            model=model,
            reasoning=reasoning,
            instructions=instructions,
            text=text,
            answer=answer,
            error=error,
        )

    return ask


def test_a_graph_comes_back():
    done = extract(
        "Maya lent Sam a bike.", Settings(), ask=fake('{"nodes": [{"id": "n1"}], "edges": []}')
    )
    assert done.graph and done.graph.nodes[0].id == "n1"
    assert "Graph this document." in done.call.instructions


def test_a_failed_call_is_an_error_not_a_crash():
    done = extract("x", Settings(), ask=fake(error="no key"))
    assert done.graph is None and done.error == "no key"


def test_an_answer_that_is_not_json_is_an_error():
    done = extract("x", Settings(), ask=fake("sorry"))
    assert done.error.startswith("could not read a graph")
