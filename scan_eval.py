"""Measure OCR, page retrieval and abstention separately over synthetic image PDFs."""

import argparse
import base64
import json
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from pypdf import PdfReader

from main import app

ROOT = Path(__file__).resolve().parent / "evaluation/scans"


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


def measure(client, case):
    path = ROOT / case["name"]
    pdf = PdfReader(path)
    rows = case["rows"]
    assert len(pdf.pages) == len(rows) and not any(p.extract_text() for p in pdf.pages)
    payload = dict(name=path.name, content=base64.b64encode(path.read_bytes()).decode(), expected=0)
    result = client.post("/api/sources", json=payload)
    if result.status_code != 200:
        raise ValueError(path.name, result.status_code, result.json())
    assert client.post("/api/sources", json=payload).json()["replayed"]
    stats = dict(
        pages=len(rows),
        exact_pages=0,
        edits=0,
        characters=0,
        top1=0,
        cited_page=0,
        exact_answers=0,
        unsupported=len(case["negative"]),
        abstained=0,
    )

    def ask(q):
        res = client.post("/api/ask", json={"question": q})
        res.raise_for_status()
        return res.json()

    for no, (truth, q) in enumerate(rows, 1):
        actual = client.get("/api/page", params=dict(name=path.name, version=1, page=no))
        actual.raise_for_status()
        text = " ".join(r["text"] for r in actual.json())
        stats["edits"] += distance(truth, text)
        stats["characters"] += len(truth)
        stats["exact_pages"] += int(truth == text)

        def matches(hit):
            return (
                hit.get("source") == path.name
                and hit["page"] == no
                and hit["version"] == 1
                and hit["ocr"]
            )

        response = ask(q)
        stats["top1"] += int(bool(response["hits"]) and matches(response["hits"][0]))
        if response["answer"] and matches(response["citation"]):
            stats["cited_page"] += 1
            stats["exact_answers"] += int(response["answer"] == truth)
    stats["abstained"] = sum(ask(q)["answer"] is None for q in case["negative"])
    return stats


def evaluate():
    with (
        TemporaryDirectory() as tmp,
        patch.dict(
            os.environ,
            DATA_DIR=tmp,
            TEAM_A_KEY=secrets.token_hex(32),
            TEAM_B_KEY=secrets.token_hex(32),
        ),
    ):
        with TestClient(
            app, headers={"Authorization": "Bearer " + os.environ["TEAM_A_KEY"]}
        ) as client:
            results = {}
            for name in ("labels", "fresh", "unseen", "locked"):
                for case in json.loads((ROOT / (name + ".json")).read_bytes()).values():
                    results[case["name"]] = measure(client, case)
            return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    results = evaluate()
    print(json.dumps(results, indent=2))
    if args.check:
        for key, r in results.items():
            if (
                r["cited_page"] != r["pages"]
                or r["top1"] != r["pages"]
                or r["abstained"] != r["unsupported"]
                or r["edits"] != 0
                or r["exact_answers"] != r["pages"]
            ):
                raise RuntimeError(key)
