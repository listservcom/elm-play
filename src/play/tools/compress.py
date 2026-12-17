"""Step 2, compress: pages become smaller pages, so they cost less to send.

Each page is turned upright (phones store rotation separately), scaled down until its longest
side fits, and saved as a JPEG with the chosen compression (JPEG quality is 100 minus that).

A page that needs no scaling or turning, and that would come out bigger as a JPEG (flat graphics,
already-compressed JPEGs), keeps its original bytes. So compression never makes a file bigger.
"""

import io

from PIL import Image, ImageOps

from play.pages import Page
from play.settings import Compress

ORIENTATION = 0x0112  # the EXIF tag for rotation; 1 means upright


def compress(pages: list[Page], settings: Compress) -> list[Page]:
    out = []
    for page in pages:
        with Image.open(io.BytesIO(page.data)) as opened:
            turned = opened.getexif().get(ORIENTATION, 1) != 1
            im = ImageOps.exif_transpose(opened).convert("RGB")
        scaled = bool(settings.longest_side) and max(im.size) > settings.longest_side
        if scaled:  # 0 keeps the original size
            im.thumbnail((settings.longest_side, settings.longest_side))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=100 - settings.compression)
        if not scaled and not turned and len(buf.getvalue()) >= len(page.data):
            out.append(page)  # the original is already the smaller file; keep it as it is
            continue
        name = page.name.rsplit(".", 1)[0] + ".jpg"
        out.append(Page(name, "image/jpeg", buf.getvalue()))
    return out
