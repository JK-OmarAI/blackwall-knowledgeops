"""Offline, one PDF per process. Only JSON on stdout, no user files on disk."""

import json
import math
import re
import sys
import unicodedata
from itertools import groupby
from pathlib import Path


def render(page, scale):
    bitmap = page.render(scale=scale)
    try:
        return bitmap.to_pil().convert("L")
    finally:
        bitmap.close()


def foreground(image):
    # Remove a full-width rule only if it touches the upper edge.
    mask = image.point(lambda x: 255 if x < 150 else 0)
    w, h = mask.size
    y = 0
    while y < h // 12 and mask.crop((0, y, w, y + 1)).histogram()[255] > 0.95 * w:
        y += 1
    mask.paste(0, (0, 0, w, y))
    return mask


def missing_lines(image, text):
    """Reject omitted ink bands independently of the OCR engine's confidence."""
    # Count separated horizontal bands. A very thin edge or isolated pixel
    # alone is not evidence of a text line. Graphics may cause extra review.
    rows = foreground(image).getprojection()[1]
    bands = sum(1 for ink, group in groupby(rows) if ink and len(list(group)) >= 3)
    return bands > sum(bool(line.strip()) for line in text.splitlines())


def one_line(image):
    from PIL import ImageOps

    mask = foreground(image)
    h = image.height
    bounds = mask.getbbox()
    if not bounds:
        return None
    left, top, right, bottom = bounds
    if (bottom - top) * 7 > right - left or (bottom - top) > h * 0.3:
        return None
    if 0 in mask.crop(bounds).getprojection()[1]:
        return None
    return ImageOps.expand(image.crop(bounds), border=20, fill=255)


def attempt(api, image, mode):
    api.SetPageSegMode(mode)
    api.SetImage(image)
    text = api.GetUTF8Text()
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf").strip()
    if (
        not 3 <= len(text) <= 15000
        or re.search(r"[<>|�]", text)
        or api.MeanTextConf() < 80
        or min(api.AllWordConfidences(), default=0) < 45
        or (re.search(r"[ء-ي]", text) and re.search(r"[\dA-Za-z]", text))
    ):
        return None
    return text


def recognize(raw, indexes, expected_pages):
    import pypdfium2 as pdf
    import tesserocr as tess

    if not 1 <= len(indexes) <= 8 or len(raw) > 3 * 1024**2:
        raise ValueError
    model = Path(__file__).resolve().parent / "model"
    doc = pdf.PdfDocument(raw)
    if len(doc) != expected_pages:
        raise ValueError
    result = []
    with tess.PyTessBaseAPI(path=str(model), lang="ara+eng", psm=tess.PSM.AUTO) as api:
        for index in indexes:
            page = doc[index]
            w, h = page.get_size()
            if not (
                40 <= min(w, h)
                and max(w, h) <= 3200
                and max(w, h) <= min(w, h) * 6
                and math.isfinite(w + h)
            ):
                raise ValueError
            scale = min(3, 2350 / max(w, h))
            image = render(page, scale)
            # A low-contrast raster can yield the same plausible error twice.
            low, high = image.getextrema()
            if high - low < 175:
                result.append(None)
                page.close()
                continue
            text = attempt(api, image, tess.PSM.AUTO)
            if text and "\n" in text:
                # Require a second render at a different scale for multi-line readings.
                # A disagreement cannot fall through to the single-line rescue.
                with tess.PyTessBaseAPI(path=str(model), lang="ara+eng") as check:
                    other = attempt(check, render(page, scale * 0.95), tess.PSM.AUTO)
                if not other or text.split() != other.split():
                    result.append(None)
                    page.close()
                    continue
            if not text:
                # Retry only a single isolated text line. Never use a line crop
                # as a substitute for a page of paragraphs.
                with tess.PyTessBaseAPI(path=str(model), lang="eng+ara") as retry:
                    for factor, mode in (
                        (3, tess.PSM.SINGLE_LINE),
                        (3.6, tess.PSM.SINGLE_LINE),
                        (3.6, tess.PSM.RAW_LINE),
                    ):
                        candidate = one_line(render(page, min(factor, 2350 / max(w, h))))
                        if candidate is None:
                            break
                        text = attempt(retry if mode != tess.PSM.RAW_LINE else api, candidate, mode)
                        if text:
                            break
            # Also check apparently single-line results and rescued crops
            # against the original page. Never retry a coverage failure.
            if text and missing_lines(image, text):
                text = None
            # Preserve positional nulls. Never commit a partial revision.
            result.append(text)
            page.close()
    doc.close()
    return result


if __name__ == "__main__":
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (40, 42))
    try:
        output = recognize(
            sys.stdin.buffer.read(3 * 1024**2 + 1), json.loads(sys.argv[1]), int(sys.argv[2])
        )
        print(json.dumps(output, ensure_ascii=True))
    except Exception:
        sys.exit(2)
