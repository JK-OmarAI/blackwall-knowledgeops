"""One file per version. DOCX manual page breaks and TXT form feeds define logical pages."""

import io
import re
import unicodedata
import zipfile

from defusedxml import ElementTree as ET
from pypdf import PdfReader

from guard import validate_zip


def docx(stream):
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


def read(name, data):
    ext = name.rsplit(".", 1)[1].lower()
    stream = io.BytesIO(data)
    if ext == "pdf" and data.startswith(b"%PDF-"):
        pdf = PdfReader(stream, strict=True)
        if pdf.is_encrypted or len(pdf.pages) > 60:
            raise ValueError
        pages = [pdf_text(page) for page in pdf.pages]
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
