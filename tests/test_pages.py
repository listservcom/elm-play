from play.settings import Compress, Transcribe
from play.steps.compress import compress
from play.steps.read import read
from play.steps.transcribe import transcribe
from tests.fakes import TRANSCRIPT, blank_pdf, fake, photo


def test_a_photo_is_one_page(tmp_path):
    got = read(photo(tmp_path / "receipt.png"))
    assert got.text is None and [p.name for p in got.pages] == ["page-1.png"]


def test_a_scanned_pdf_becomes_pages(tmp_path):
    got = read(blank_pdf(tmp_path / "scan.pdf"))
    assert got.text is None and [p.name for p in got.pages] == ["page-1.png"]


def test_compress_fits_the_longest_side(tmp_path):
    page = read(photo(tmp_path / "receipt.png", (3000, 2000))).pages[0]
    small = compress([page], Compress(longest_side=600))[0]
    assert small.name == "page-1.jpg"
    assert small.size()["width"] == 600 and small.size()["height"] == 400
    assert len(small.data) < len(page.data)


def test_transcribe_asks_for_plain_text(tmp_path):
    page = read(photo(tmp_path / "receipt.png")).pages[0]
    done = transcribe([page], Transcribe(), ask=fake())
    assert done.text == TRANSCRIPT
    assert done.call.images == ["page-1.png"]
