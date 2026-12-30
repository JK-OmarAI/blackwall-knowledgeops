"""Separate frozen challenge. Run unchanged against either checkout."""

import json
import sys
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path.cwd()))
from parse import ScanReview, read  # noqa: E402

ROOT = Path(__file__).resolve().parent / "evaluation/challenge"


def measure(root=ROOT):
    results = {}
    for language, rows in json.loads((root / "truth.json").read_bytes()).items():
        for i in [*range(len(rows)), None]:
            name = language + ("-bundle" if i is None else str(i)) + ".pdf"
            path = root / name
            expected = rows if i is None else [rows[i]]
            pages = PdfReader(path).pages
            assert len(pages) == len(expected) and not any(p.extract_text() for p in pages)
            try:
                scanned = []
                count, parts = read(name, path.read_bytes(), scanned=scanned)
                assert count == len(expected) and scanned == list(range(1, count + 1))
                exact = all(
                    " ".join(t for n, t in parts if n == j) == " ".join(lines)
                    for j, lines in enumerate(expected, 1)
                )
                results[name] = {"status": "exact" if exact else "incorrect"}
            except ScanReview as exc:
                results[name] = {"status": "review", "pages": list(getattr(exc, "pages", ()))}
    return results


if __name__ == "__main__":
    results = {
        "gate-" + name: measure(ROOT.parent / name)
        for name in ("challenge", "confirmation", "independent")
    }
    print(json.dumps(results, indent=2))
    if "--check" in sys.argv:
        recorded = json.loads((ROOT.parents[1] / "docs/challenge.json").read_bytes())
        for name, cases in results.items():
            if any(case["status"] == "incorrect" for case in cases.values()):
                raise SystemExit("Incorrect OCR accepted. Hold this revision.")
            if cases != recorded[name]:
                raise SystemExit("OCR changed. Inspect the readings and review decisions.")
