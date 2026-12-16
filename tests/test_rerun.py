import json

import pytest

from play import runs
from play.settings import Settings
from tests.fakes import fake, photo


def summary_of(folder):
    return json.loads((folder / "summary.json").read_text())


def test_extract_again_reuses_the_steps_before(tmp_path):
    root = tmp_path / "runs"
    picture = photo(tmp_path / "receipt.png")
    first = runs.run_sample(picture, Settings(), root, ask=fake())
    settings = Settings()
    settings.extract.reasoning = "high"
    settings.transcribe.reasoning = "high"  # not used: transcribe is copied from the first run
    again = runs.run_sample(picture, settings, root, ask=fake(), origin=first, start="extract")
    s = summary_of(again)
    assert s["steps"] == ["read", "compress", "transcribe", "extract"]
    assert s["reused"] == ["read", "compress", "transcribe"] and s["reused_from"] == first.name
    assert s["input_tokens"] == 10  # only extract asked a model
    assert (
        s["settings"]["transcribe"]["reasoning"] == "low"
    )  # the settings the copied steps ran with
    assert s["settings"]["extract"]["reasoning"] == "high"
    assert (again / "3-transcribe" / "text.txt").read_text() == (
        first / "3-transcribe" / "text.txt"
    ).read_text()
    assert "CORNER CYCLES" in json.loads((again / "4-extract" / "call.json").read_text())["text"]


def test_compress_again_reuses_only_the_read_step(tmp_path):
    root = tmp_path / "runs"
    picture = photo(tmp_path / "receipt.png")
    first = runs.run_sample(picture, Settings(), root, ask=fake())
    settings = Settings()
    settings.compress.compression = 60
    again = runs.run_sample(picture, settings, root, ask=fake(), origin=first, start="compress")
    s = summary_of(again)
    assert s["reused"] == ["read"]
    assert s["input_tokens"] == 20  # transcribe and extract asked
    assert s["settings"]["compress"]["compression"] == 60


def test_a_text_run_has_no_pages_to_transcribe(tmp_path):
    root = tmp_path / "runs"
    text = tmp_path / "bike.txt"
    text.write_text("Maya lent Sam a bike.\n")
    first = runs.run_sample(text, Settings(), root, ask=fake())
    with pytest.raises(ValueError, match="no pages to transcribe"):
        runs.run_sample(
            photo(tmp_path / "receipt.png"),
            Settings(),
            root,
            ask=fake(),
            origin=first,
            start="transcribe",
        )
    assert len(runs.all_runs(root)) == 1  # nothing was made
