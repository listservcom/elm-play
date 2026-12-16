from play.graph import read_graph

ANSWER = '{"nodes": [{"id": "n1"}, {"id": "n2", "kind": "Sam"}], "edges": [{"id": "e1", "s": "n1", "t": "n2"}]}'


def test_short_keys_become_clear_names():
    edge = read_graph(ANSWER).edges[0]
    assert (edge.source, edge.target) == ("n1", "n2")


def test_clear_names_are_read_too():
    g = read_graph('{"nodes": [], "edges": [{"id": "e1", "source": "a", "target": "b"}]}')
    assert g.edges[0].source == "a"


def test_compact_and_full_views():
    g = read_graph(ANSWER)
    assert '"s": "n1"' in g.show("compact")
    assert '"source": "n1"' in g.show("full")


def test_extras_are_kept_and_listed():
    assert read_graph(ANSWER).extras() == ["nodes[].kind"]


def test_problems():
    g = read_graph(
        '{"nodes": [{"id": "n1"}, {"id": "n1"}], "edges": [{"id": "e1", "s": "n1", "t": "n9"}]}'
    )
    assert g.problems() == [
        "node id n1 is used more than once",
        "edge e1: its target n9 is not a node",
    ]


def test_a_fenced_answer_is_read():
    assert len(read_graph("```json\n" + ANSWER + "\n```").nodes) == 2


def test_label_is_written_l_in_the_compact_view_and_either_is_read():
    g = read_graph(
        '{"nodes": [{"id": "n1", "l": "Maya"}, {"id": "n2", "label": "Acme"}, {"id": "n3"}],'
        ' "edges": [{"id": "e1", "s": "n1", "t": "n2", "l": "founded"}]}'
    )
    assert [n.label for n in g.nodes] == ["Maya", "Acme", None]
    compact = g.model_dump(by_alias=True)
    assert compact["nodes"][0] == {"id": "n1", "l": "Maya"} and compact["nodes"][2] == {"id": "n3"}
    assert compact["edges"][0] == {"id": "e1", "s": "n1", "t": "n2", "l": "founded"}
    assert g.model_dump()["edges"][0]["label"] == "founded"
    assert g.extras() == []  # label is part of the shape now
