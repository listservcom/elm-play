from play import runs
from play.runs import Summary
from play.settings import Settings


def test_a_run_left_running_is_closed_and_others_are_kept(tmp_path):
    stale = tmp_path / "2026-01-01-0000-old"
    done = tmp_path / "2026-01-01-0100-done"
    for folder, running in [(stale, True), (done, False)]:
        folder.mkdir()
        summary = Summary(run=folder.name, sample="x.txt", started="2026-01-01T00:00:00",
                          settings=Settings(), running=running)
        (folder / "summary.json").write_text(summary.model_dump_json())
    closed = runs.close_stale(tmp_path)
    assert closed == [stale.name]
    fixed = Summary.model_validate_json((stale / "summary.json").read_text())
    assert fixed.running is False
    assert "stopped" in fixed.error
    assert (stale / "error.txt").exists()
    assert Summary.model_validate_json((done / "summary.json").read_text()).running is False
    assert not (done / "error.txt").exists()


def test_no_runs_folder_is_fine(tmp_path):
    assert runs.close_stale(tmp_path / "missing") == []
