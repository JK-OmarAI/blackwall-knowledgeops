"""One file per version. DOCX manual page breaks and TXT form feeds define logical pages."""

import io
import re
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


def read(name, data):
    ext = name.rsplit(".", 1)[1].lower()
    stream = io.BytesIO(data)
    if ext == "pdf" and data.startswith(b"%PDF-"):
        pdf = PdfReader(stream, strict=True)
        if pdf.is_encrypted or len(pdf.pages) > 60:
            raise ValueError
        pages = [page.extract_text() for page in pdf.pages]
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
