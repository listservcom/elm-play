"""Step 2, compress: pages become smaller pages, so they cost less to send.

Each page is turned upright (phones store rotation separately), scaled down until its longest
side fits, and saved as a JPEG with the chosen compression (JPEG quality is 100 minus that). Pages already small enough are only
re-saved, so the compression setting always applies.
"""

import io

from PIL import Image, ImageOps

from play.pages import Page
from play.settings import Compress


def compress(pages: list[Page], settings: Compress) -> list[Page]:
    out = []
    for page in pages:
        with Image.open(io.BytesIO(page.data)) as opened:
            im = ImageOps.exif_transpose(opened).convert("RGB")
        if settings.longest_side:  # 0 keeps the original size
            im.thumbnail((settings.longest_side, settings.longest_side))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=100 - settings.compression)
        name = page.name.rsplit(".", 1)[0] + ".jpg"
        out.append(Page(name, "image/jpeg", buf.getvalue()))
    return out
