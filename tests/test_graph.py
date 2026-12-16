from play.graph import read_graph

ANSWER = '{"nodes": [{"id": "n1"}, {"id": "n2", "label": "Sam"}], "edges": [{"id": "e1", "s": "n1", "t": "n2"}]}'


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
    assert read_graph(ANSWER).extras() == ["nodes[].label"]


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
