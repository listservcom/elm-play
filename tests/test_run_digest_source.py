from play import digest, runs
from play.settings import Settings
from tests.fakes import fake


def test_run_copy_includes_the_original_text(tmp_path, monkeypatch):
    sample = tmp_path / "Bike.txt"
    sample.write_text("Maya lent Sam a bike.\n")
    folder = runs.run_sample(sample, Settings(), tmp_path / "runs", ask=fake())
    monkeypatch.setattr(digest.runs, "find", lambda name: folder)
    text = digest.run_digest(folder.name)
    assert "original text:\nMaya lent Sam a bike." in text
    assert "graph (compact):" in text


def test_source_lines_for_a_photo_use_the_transcription(tmp_path):
    folder = tmp_path / "run"
    (folder / "1-read").mkdir(parents=True)
    (folder / "1-read" / "original.png").write_bytes(b"x")
    (folder / "3-transcribe").mkdir()
    (folder / "3-transcribe" / "text.txt").write_text("Order total $15.81\n")
    lines = digest.source_lines(folder)
    assert lines[0] == "original: original.png (transcription below)"
    assert lines[-1] == "Order total $15.81"


def test_a_pdf_with_its_own_text_uses_the_read_step_text(tmp_path):
    folder = tmp_path / "run"
    (folder / "1-read").mkdir(parents=True)
    (folder / "1-read" / "original.pdf").write_bytes(b"%PDF")
    (folder / "1-read" / "text.txt").write_text("Order # 114 total $15.81\n")
    lines = digest.source_lines(folder)
    assert lines[-1] == "Order # 114 total $15.81"
    assert lines[0] == "original: original.pdf (text read from the file below)"
