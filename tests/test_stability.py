from play.graph import Graph
from play.stability import combine


def g(nodes, edges=()):
    return Graph.model_validate(
        {
            "nodes": [{"id": i, "label": label} for i, label in nodes],
            "edges": [
                {"id": f"e{k}", "s": s, "t": t, "label": lab}
                for k, (s, t, lab) in enumerate(edges, 1)
            ],
        }
    )


def test_items_match_by_label_not_by_id():
    a = g([("n1", "Maya"), ("n2", "Acme")], [("n1", "n2", "founded")])
    b = g([("n7", " maya "), ("n3", "ACME")], [("n7", "n3", "Founded")])
    out = combine([a, b])
    assert [n["seen"] for n in out["full"]["nodes"]] == ["2/2", "2/2"]
    assert [e["seen"] for e in out["full"]["edges"]] == ["2/2"]
    assert out["stable"] == 100 and out["oneoffs"] == 0


def test_a_one_off_lowers_stable_and_is_counted():
    a = g([("n1", "Maya"), ("n2", "Acme")])
    b = g([("n1", "Maya"), ("n2", "Acme"), ("n3", "Zed")])
    out = combine([a, b])
    assert out["oneoffs"] == 1 and out["stable"] == 67  # 2 of 3 distinct items were in both runs
    assert out["full"]["nodes"][-1]["seen"] == "1/2"  # one-offs sort last


def test_stable_needs_at_least_80_percent_of_runs():
    runs = [g([("n1", "A"), ("n2", "B")])] * 4 + [g([("n1", "A")])]
    out = combine(runs)
    # B is in 4 of 5 runs: exactly 80%, so it counts as stable
    assert out["stable"] == 100 and out["oneoffs"] == 0


def test_one_run_has_no_numbers():
    out = combine([g([("n1", "A")])])
    assert out["stable"] is None and out["oneoffs"] is None and out["runs"] == 1


def test_an_edge_with_a_missing_end_keeps_the_end_as_written():
    out = combine([g([("n1", "A")], [("n1", "n9", "x")]), g([("n1", "A")], [("n1", "n9", "x")])])
    assert out["full"]["edges"][0]["target"] == "n9" and out["full"]["edges"][0]["seen"] == "2/2"


def test_unlabeled_nodes_only_match_themselves():
    a = Graph.model_validate({"nodes": [{"id": "n1"}], "edges": []})
    out = combine([a, a])
    assert len(out["full"]["nodes"]) == 2  # nothing to match on, so they are not merged


def test_compact_uses_short_edge_keys():
    out = combine([g([("n1", "A"), ("n2", "B")], [("n1", "n2", "x")])] * 2)
    assert set(out["compact"]["edges"][0]) >= {"id", "s", "t", "seen"}
    assert set(out["full"]["edges"][0]) >= {"id", "source", "target", "seen"}
