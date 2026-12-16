# 36 · Compress never makes a picture bigger

A page is kept as its original file when all of these hold:
- it doesn't need resizing (its longest side is already within the limit),
- it doesn't need turning (no EXIF rotation),
- the JPEG would be the same size or bigger.

Then the original bytes, name and type go on to the next step. Pages that are resized are always saved as
JPEG, even if that is bigger, so the longest-side limit still holds.

Transcription sees the original pixels for these pages, so text edges keep their detail.
