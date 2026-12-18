from play.pages import Page
from play.settings import Extract
from play.tools.extract import extract
from tests.fakes import fake

PAGE = Page("page-1.jpg", "image/jpeg", b"x")


def test_a_graph_comes_back():
    done = extract(
        "Maya lent Sam a bike.", Extract(), ask=fake('{"nodes": [{"id": "n1"}], "edges": []}')
    )
    assert done.graph and done.graph.nodes[0].id == "n1"
    assert "Graph it." in done.call.instructions  # the base this test folder holds


def test_pages_go_along_unless_turned_off():
    assert extract("x", Extract(), [PAGE], ask=fake()).call.images == ["page-1.jpg"]
    assert extract("x", Extract(images="never"), [PAGE], ask=fake()).call.images == []


def test_unclear_transcripts_send_the_pages_only_when_asked():
    clean, unclear = "Maya lent Sam a bike.", "[unclear: smudge]\nMaya lent Sam a bike."
    assert extract(clean, Extract(images="unclear"), [PAGE], ask=fake()).call.images == []
    assert extract(unclear, Extract(images="unclear"), [PAGE], ask=fake()).call.images == [
        "page-1.jpg"
    ]
    assert extract(clean, Extract(images="always"), [PAGE], ask=fake()).call.images == [
        "page-1.jpg"
    ]


def test_a_failed_call_is_an_error_not_a_crash():
    done = extract("x", Extract(), ask=fake(error="no key"))
    assert done.graph is None and done.error == "no key"


def test_an_answer_that_is_not_json_is_an_error():
    done = extract("x", Extract(), ask=fake("sorry"))
    assert done.error.startswith("could not read a graph")
