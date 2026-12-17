import json

from play import runs
from play.settings import Settings
from play.tools.transcribe import unclear_count
from tests.fakes import fake, photo

UNCLEAR = "[unclear: a smudge over the total]\nCORNER CYCLES\nTire repair  $12.00"
CLEAR = "CORNER CYCLES\nTire repair  $12.00"


def summary_of(folder):
    return json.loads((folder / "summary.json").read_text())


def answers(*transcripts):
    """A model stand-in: each transcribe call gets the next transcript, so a re-read can say something new."""
    seen = iter(transcripts)

    def ask(model, instructions, text, reasoning="low", pages=None, json=True, temperature=None):
        transcript = next(seen) if not json else None
        return fake(transcript=transcript or "")(
            model, instructions, text, reasoning, pages, json, temperature
        )

    return ask


def test_unclear_lines_are_counted():
    assert unclear_count(UNCLEAR) == 1 and unclear_count(CLEAR) == 0 and unclear_count(None) == 0


def test_an_unclear_reading_is_read_again_at_the_original_size(tmp_path):
    settings = Settings()
    settings.transcribe.retry_unclear = 1
    settings.extract.images = "unclear"
    root = tmp_path / "runs"
    folder = runs.run_sample(
        photo(tmp_path / "receipt.png"), settings, root, ask=answers(UNCLEAR, CLEAR)
    )
    s = summary_of(folder)
    assert s["reread"] is True
    assert s["transcribe_tries"] == 2 and s["transcribe_from"] == "original"
    assert (folder / "2-compress").is_dir()
    assert (folder / "3-transcribe" / "text.txt").read_text() == CLEAR + "\n"
    assert (folder / "3-transcribe" / "first.txt").read_text() == UNCLEAR + "\n"
    # the clean re-read goes to extraction as text only, because images are sent only when unclear
    assert json.loads((folder / "4-extract" / "call.json").read_text())["images"] == []


def test_a_clean_reading_is_not_read_again(tmp_path):
    settings = Settings()
    settings.transcribe.retry_unclear = 1
    folder = runs.run_sample(
        photo(tmp_path / "receipt.png"), settings, tmp_path / "runs", ask=fake()
    )
    assert summary_of(folder)["reread"] is False
    assert (
        summary_of(folder)["transcribe_tries"] == 1
        and summary_of(folder)["transcribe_from"] == "compressed"
    )
    assert not (folder / "3-transcribe" / "first.txt").exists()


def test_question_marks_standing_for_unreadable_characters_are_counted():
    assert unclear_count("Lot # 89?A2\nVIS 2013") == 1
    assert unclear_count("Patient name: Ana la V?x") == 1
    assert unclear_count("Lot # 72?04 and D?K") == 2
    # a question mark that ends a sentence is not a gap
    assert unclear_count("Is it paid? Yes.\nWho paid?") == 0
