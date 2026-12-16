from play import runs
from play.settings import Settings
from play.studio.server import run_info
from tests.test_runs import GRAPH, fake, sample


def test_run_info_has_what_the_page_shows(tmp_path):
    folder = runs.run_sample(sample(tmp_path), Settings(), tmp_path / "runs", ask=fake(GRAPH))
    info = run_info(folder)
    assert info["read"]["text"] == "Maya lent Sam a bike.\n"
    assert "Graph this document." in info["extract"]["prompt"]
    assert info["extract"]["graph"]["compact"]["edges"][0]["s"] == "n1"
    assert info["extract"]["graph"]["full"]["edges"][0]["source"] == "n1"
    assert info["extract"]["graph"]["full"]["nodes"][0]["label"] == "Maya"


def test_run_info_after_a_failed_call(tmp_path):
    folder = runs.run_sample(
        sample(tmp_path), Settings(), tmp_path / "runs", ask=fake(error="no key")
    )
    info = run_info(folder)
    assert info["extract"]["graph"] is None
    assert info["extract"]["call"]["error"] == "no key"
