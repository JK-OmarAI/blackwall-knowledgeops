"""One file per version. DOCX manual page breaks and TXT form feeds define logical pages."""

import io
import json
import os
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

from defusedxml import ElementTree as ET
from pypdf import PdfReader


def docx(stream):
    from guard import validate_zip

    validate_zip(stream)
    with zipfile.ZipFile(stream) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    text = []
    for p in root.iter(ns + "p"):
        for node in p.iter():
            if node.tag == ns + "t":
                text.append(node.text or "")
            elif node.tag == ns + "br":
                text.append("\f" if node.get(ns + "type") == "page" else "\n")
            elif node.tag == ns + "tab":
                text.append(" ")
        text.append("\n")
    return "".join(text).split("\f")


# PDF text operators can emit the glyphs in visual (left-to-right) order.
# Reverse the glyph stream only for confirmed visual Arabic lines. Preserve
# contiguous left-to-right numbers and identifiers, then expand ligatures.
SHAPED = re.compile(r"[\ufb50-\ufdff\ufe70-\ufefc]")
ARABIC = re.compile(r"[ء-ي\ufb50-\ufdff\ufe70-\ufefc]")
LTR_ATOM = re.compile(r"[A-Za-z0-9٠-٩]+(?:[.:/_+-][A-Za-z0-9٠-٩]+)*|.", re.S)


def arabic_line(line):
    if not ARABIC.search(line):
        return line
    # Initial and final positional forms reveal the order even without punctuation.
    visual = logical = 0
    for token in line.split():
        letters = ARABIC.findall(token)
        if len(letters) < 2:
            continue
        first, last = (unicodedata.name(ch, "") for ch in (letters[0], letters[-1]))
        visual += int("FINAL FORM" in first) + int("INITIAL FORM" in last)
        logical += int("INITIAL FORM" in first) + int("FINAL FORM" in last)
    if visual == logical:
        raise ValueError("Ambiguous RTL order")
    if visual > logical:
        line = "".join(reversed(LTR_ATOM.findall(line)))
    line = re.sub(r"([\u064b-\u065f]) +(?=" + ARABIC.pattern + ")", r"\1", line)
    # Chromium can position a mark after a lam-alef ligature.
    line = re.sub(r"[\ufefb\ufefc]\u064b", "لًا", line)
    line = re.sub(r" +(?=[.،؟!])", "", line)
    return unicodedata.normalize("NFKC", line)


def pdf_text(page):
    plain = page.extract_text()
    if len(plain) > 120000:
        raise ValueError("Oversized page")
    if not ARABIC.search(plain):
        return plain
    if not SHAPED.search(plain):
        raise ValueError("Unverified Arabic character order")
    layout = page.extract_text(extraction_mode="layout")
    if len(layout) > 120000 or not SHAPED.search(layout) or "\ufffd" in layout:
        raise ValueError("Unsupported PDF layout")
    return "\n".join(arabic_line(line) for line in layout.splitlines())


class ScanReview(ValueError):
    """A whole revision must be reviewed when any scanned page is uncertain."""

    def __init__(self, pages=()):
        self.pages = tuple(pages)
        super().__init__("Manual review required")


def isolated(worker, data, *args):
    if len(data) > 3 * 1024**2:
        raise ValueError
    worker = Path(__file__).resolve().with_name(worker)
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG"}
    }
    env["OMP_THREAD_LIMIT"] = "1"
    options = {}
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        options.update(creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=startup)
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(worker), *args],
            cwd=worker.parent,
            env=env,
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=45,
            **options,
        )
        if len(proc.stdout) > 2 * 1024**2:
            raise ValueError
        return json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ScanReview from exc


def recognize(data, indexes, count):
    if not 1 <= len(indexes) <= 8:
        raise ScanReview
    numbers = tuple(i + 1 for i in indexes)
    try:
        texts = isolated("ocr_worker.py", data, json.dumps(indexes), str(count))
    except ScanReview as exc:
        raise ScanReview(numbers) from exc
    if not isinstance(texts, list) or len(texts) != len(indexes):
        raise ScanReview(numbers)
    missing = [
        n
        for n, t in zip(numbers, texts, strict=True)
        if not isinstance(t, str) or not t.strip() or len(t) > 15000
    ]
    if missing:
        raise ScanReview(missing)
    return texts


def native_pages(data):
    pdf = PdfReader(io.BytesIO(data), strict=True)
    if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 60:
        raise ValueError
    pages = []
    total = 0
    for page in pdf.pages:
        text = pdf_text(page)
        total += len(text)
        if total > 120000:
            raise ValueError
        pages.append(text)
    return pages


def read(name, data, *, scanned=None):
    ext = name.rsplit(".", 1)[1].lower()
    stream = io.BytesIO(data)
    if ext == "pdf" and data.startswith(b"%PDF-"):
        pages = isolated("parse.py", data)
        if (
            not isinstance(pages, list)
            or not 1 <= len(pages) <= 60
            or not all(isinstance(t, str) for t in pages)
        ):
            raise ValueError
        missing = [i for i, text in enumerate(pages) if not text.strip()]
        if missing:
            for i, text in zip(missing, recognize(data, missing, len(pages)), strict=True):
                pages[i] = text
                if scanned is not None:
                    scanned.append(i + 1)
    elif ext == "txt":
        pages = data.decode("utf-8-sig").split("\f")
    elif ext == "docx":
        pages = docx(stream)
    else:
        raise ValueError
    if len(pages) > 60 or sum(map(len, pages)) > 120000:
        raise ValueError
    result = []
    for no, page in enumerate(pages, 1):
        if "\0" in page:
            raise ValueError
        # Separate uppercase display headings without assuming a vendor or a fixed page title.
        page = re.sub(r"(?m)^([A-Z0-9 ./&_-]{4,100})\n", r"\1\n\n", page)
        for sentence in re.split(r"(?<=[.?!؟])\s+|\n\s*\n", page):
            sentence = " ".join(sentence.split())
            while sentence:
                end = len(sentence) if len(sentence) <= 600 else sentence.rfind(" ", 0, 600)
                if end < 1:
                    raise ValueError
                result.append((no, sentence[:end]))
                sentence = sentence[end:].strip()
    if not 1 <= len(result) <= 350:
        raise ValueError
    return len(pages), result


if __name__ == "__main__":
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (40, 42))
    raw = sys.stdin.buffer.read(3 * 1024**2 + 1)
    if len(raw) > 3 * 1024**2:
        sys.exit(2)
    print(json.dumps(native_pages(raw), ensure_ascii=True))
