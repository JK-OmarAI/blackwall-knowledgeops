"""Fetch pinned, non-executable model artifacts. Run once during setup."""

import hashlib
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile

BASE = Path(__file__).resolve().parents[1] / "model"
REV = "751bff37182d3f1213fa05d7196b954e230abad9"
FILES = {
    "tokenizer.json": ("da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0", 711661),
    "onnx/model_quantized.onnx": (
        "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
        22972370,
    ),
}


E5 = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78"
MINILM = f"https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/{REV}"
ARABIC = {
    "tokenizer.json": (
        "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
        17082730,
    ),
    "onnx/model_quantized.onnx": (
        "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
        118308185,
    ),
}


TESS = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/e12c65a915945e4c28e237a9b52bc4a8f39a0cec"
LANGUAGES = {
    "ara.traineddata": (
        "ab9d157d8e38ca00e7e39c7d5363a5239e053f5b0dbdb3167dde9d8124335896",
        12603724,
    ),
    "eng.traineddata": (
        "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba",
        15400601,
    ),
}


def verify(fetch=False):
    verify_files(TESS, LANGUAGES, "", fetch)
    for url, files, prefix in ((MINILM, FILES, ""), (E5, ARABIC, "ar-")):
        verify_files(url, files, prefix, fetch)


def verify_files(base, files, prefix, fetch):
    for name, (digest, size) in files.items():
        path = BASE / (prefix + Path(name).name)
        if fetch and not path.exists():
            BASE.mkdir(exist_ok=True)
            url = f"{base}/{name}"
            with urllib.request.urlopen(url, timeout=240) as r:
                data = r.read(size + 1)
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Untrusted model response")
            with NamedTemporaryFile(dir=BASE, delete=False) as tmp:
                tmp.write(data)
            Path(tmp.name).replace(path)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Missing or invalid local model. Check scripts/model.py.")


if __name__ == "__main__":
    verify(True)
    print("Model checksums verified")
