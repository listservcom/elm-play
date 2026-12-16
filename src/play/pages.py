"""Pages: the images of a sample. A photo is one page; a scanned PDF has one page per sheet."""

from dataclasses import dataclass


@dataclass
class Page:
    name: str
    """The file name it is saved under in a run, like page-1.jpg."""
    media_type: str
    """image/jpeg, image/png or image/webp."""
    data: bytes

    def size(self) -> dict:
        """Width and height in pixels, and file size in kilobytes."""
        import io

        from PIL import Image

        with Image.open(io.BytesIO(self.data)) as im:
            return {"width": im.width, "height": im.height, "kb": round(len(self.data) / 1024, 1)}
