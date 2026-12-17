import json

from play import runs
from play.settings import Settings
from tests.fakes import fake, photo


def sample(tmp_path, name="Bike Story.txt"):
    path = tmp_path / name
    path.write_text("Maya lent Sam a bike.\n")
    return path


def files_in(folder):
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def test_a_text_run_is_a_readable_folder(tmp_path):
    folder = runs.run_sample(sample(tmp_path), Settings(), tmp_path / "runs", ask=fake())
    assert folder.name.endswith("-bike-story")
    assert files_in(folder) == [
        "1-read/original.txt",
        "1-read/text.txt",
        "4-extract/call.json",
        "4-extract/graph.json",
        "4-extract/prompt.md",
        "log.jsonl",
        "settings.json",
        "summary.json",
    ]
    summary = json.loads((folder / "summary.json").read_text())
    assert summary["steps"] == ["read", "extract"]
    assert (summary["nodes"], summary["edges"]) == (2, 1)
    assert summary["extras"] == ["nodes[].kind"]
    assert summary["problems"] == ["edge e1: its target n3 is not a node"]


def test_a_photo_runs_all_four_steps(tmp_path):
    folder = runs.run_sample(
        photo(tmp_path / "receipt.png"), Settings(), tmp_path / "runs", ask=fake()
    )
    assert files_in(folder) == [
        "1-read/original.png",
        "1-read/page-1.png",
        "2-compress/page-1.jpg",
        "2-compress/sizes.json",
        "3-transcribe/call.json",
        "3-transcribe/prompt.md",
        "3-transcribe/text.txt",
        "4-extract/call.json",
        "4-extract/graph.json",
        "4-extract/prompt.md",
        "log.jsonl",
        "settings.json",
        "summary.json",
    ]
    summary = json.loads((folder / "summary.json").read_text())
    assert summary["steps"] == ["read", "compress", "transcribe", "extract"]
    assert summary["pages"] == 1 and summary["input_tokens"] == 20  # two calls
    extract_call = json.loads((folder / "4-extract" / "call.json").read_text())
    assert "CORNER CYCLES" in extract_call["text"]  # the transcript went on to extract
    assert extract_call["images"] == ["page-1.jpg"]  # with the compressed page


def test_an_error_is_saved_with_the_run(tmp_path):
    folder = runs.run_sample(
        sample(tmp_path), Settings(), tmp_path / "runs", ask=fake(error="no key")
    )
    assert (folder / "error.txt").read_text() == "extract: no key\n"
    assert (folder / "4-extract" / "call.json").exists()  # still see what was sent


def test_a_failed_transcribe_stops_the_run(tmp_path):
    folder = runs.run_sample(
        photo(tmp_path / "r.png"), Settings(), tmp_path / "runs", ask=fake(error="no key")
    )
    assert (folder / "error.txt").read_text() == "transcribe: no key\n"
    assert not (folder / "4-extract").exists()


def test_a_file_we_cant_read_is_an_error_too(tmp_path):
    odd = tmp_path / "notes.docx"
    odd.write_bytes(b"x")
    folder = runs.run_sample(odd, Settings(), tmp_path / "runs", ask=fake())
    assert (folder / "error.txt").read_text().startswith("read:")


def test_same_minute_runs_get_their_own_folders(tmp_path):
    root, s = tmp_path / "runs", sample(tmp_path)
    a = runs.run_sample(s, Settings(), root, ask=fake())
    b = runs.run_sample(s, Settings(), root, ask=fake())
    assert a != b and b.name.startswith(a.name)


def test_list_find_and_delete(tmp_path):
    root, s = tmp_path / "runs", sample(tmp_path)
    runs.run_sample(s, Settings(), root, ask=fake())
    newest = runs.run_sample(s, Settings(), root, ask=fake())
    assert [r.run for r in runs.all_runs(root)][0] == newest.name
    assert runs.find("last", root) == newest
    runs.delete(newest)
    assert len(runs.all_runs(root)) == 1


def test_older_runs_are_left_out_not_a_crash(tmp_path):
    root = tmp_path / "runs"
    (root / "old").mkdir(parents=True)
    (root / "old" / "summary.json").write_text('{"run": "old"}')
    assert runs.all_runs(root) == [] and runs.old_runs(root) == [root / "old"]
