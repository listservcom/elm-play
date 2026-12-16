from play.graph import Graph


def test_edge_predicate_read_from_p_or_l():
    g = Graph.model_validate(
        {
            "nodes": [{"id": "n1", "l": "Alice"}, {"id": "n2", "l": "Bob"}],
            "edges": [
                {"id": "e1", "s": "n1", "p": "knows", "t": "n2"},
                {"id": "e2", "s": "n2", "l": "owns", "t": "n1"},
                {"id": "e3", "s": "n1", "t": "n2"},
            ],
        }
    )
    assert [e.label for e in g.edges] == ["knows", "owns", None]
    compact = g.model_dump(by_alias=True)["edges"]
    assert compact[0]["l"] == "knows"
    assert "l" not in compact[2]
