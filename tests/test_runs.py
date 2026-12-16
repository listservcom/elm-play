import json

from play import runs
from play.ask import Call
from play.settings import Settings

GRAPH = '{"nodes": [{"id": "n1", "label": "Maya"}, {"id": "n2"}], "edges": [{"id": "e1", "s": "n1", "t": "n3"}]}'


def fake(answer="", error=""):
    def ask(model, instructions, text, reasoning):
        return Call(
            model=model,
            reasoning=reasoning,
            instructions=instructions,
            text=text,
            answer=answer,
            error=error,
            input_tokens=10,
            output_tokens=5,
        )

    return ask


def sample(tmp_path, name="Bike Story.txt"):
    path = tmp_path / name
    path.write_text("Maya lent Sam a bike.\n")
    return path


def test_a_run_is_a_readable_folder(tmp_path):
    root = tmp_path / "runs"
    folder = runs.run_sample(sample(tmp_path), Settings(), root, ask=fake(GRAPH))
    assert folder.name.endswith("-bike-story")
    files = sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())
    assert files == [
        "1-read/original.txt",
        "1-read/text.txt",
        "4-extract/call.json",
        "4-extract/graph.json",
        "4-extract/prompt.md",
        "settings.json",
        "summary.json",
    ]
    summary = json.loads((folder / "summary.json").read_text())
    assert (summary["nodes"], summary["edges"]) == (2, 1)
    assert summary["extras"] == ["nodes[].label"]
    assert summary["problems"] == ["edge e1: its target n3 is not a node"]


def test_an_error_is_saved_with_the_run(tmp_path):
    folder = runs.run_sample(
        sample(tmp_path), Settings(), tmp_path / "runs", ask=fake(error="no key")
    )
    assert (folder / "error.txt").read_text() == "extract: no key\n"
    assert (folder / "4-extract" / "call.json").exists()  # still see what was sent


def test_a_file_we_cant_read_is_an_error_too(tmp_path):
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"x")
    folder = runs.run_sample(photo, Settings(), tmp_path / "runs", ask=fake(GRAPH))
    assert (folder / "error.txt").read_text().startswith("read:")


def test_same_minute_runs_get_their_own_folders(tmp_path):
    root, s = tmp_path / "runs", sample(tmp_path)
    a = runs.run_sample(s, Settings(), root, ask=fake(GRAPH))
    b = runs.run_sample(s, Settings(), root, ask=fake(GRAPH))
    assert a != b and b.name.startswith(a.name)


def test_list_find_and_delete(tmp_path):
    root, s = tmp_path / "runs", sample(tmp_path)
    runs.run_sample(s, Settings(), root, ask=fake(GRAPH))
    newest = runs.run_sample(s, Settings(reasoning="high"), root, ask=fake(GRAPH))
    assert [r.run for r in runs.all_runs(root)][0] == newest.name
    assert runs.find("last", root) == newest
    runs.delete(newest)
    assert len(runs.all_runs(root)) == 1
