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
