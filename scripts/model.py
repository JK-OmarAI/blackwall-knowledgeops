"""Fetch two pinned, non-executable model artifacts. Run once during setup."""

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


def verify(fetch=False):
    for name, (digest, size) in FILES.items():
        path = BASE / Path(name).name
        if fetch and not path.exists():
            BASE.mkdir(exist_ok=True)
            url = f"https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/{REV}/{name}"
            with urllib.request.urlopen(url, timeout=75) as r:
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
