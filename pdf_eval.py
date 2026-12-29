"""Read the tracked PDF bytes, exercise the API and verify exact page citations."""

import argparse
import base64
import json
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app

BASE = Path(__file__).parent / "evaluation"


def check_source(client, name, pages):
    if Path(name).name != name or not name.endswith(".pdf"):
        raise ValueError("Invalid PDF fixture")
    raw = (BASE / "pdf" / name).read_bytes()
    response = client.post(
        "/api/sources", json=dict(name=name, content=base64.b64encode(raw).decode(), expected=0)
    )
    response.raise_for_status()
    labels = {}
    for n, expected in enumerate(pages, 1):
        result = client.get("/api/page", params=dict(name=name, version=1, page=n))
        result.raise_for_status()
        actual = result.json()
        if [r["text"] for r in actual] != expected:
            raise ValueError((name, n, actual, expected))
        for i, r in enumerate(actual):
            labels[name, n, i] = (expected[i], r["position"])
    return labels


def evaluate(client, truth):
    labels = {}
    for name, pages in truth["sources"].items():
        labels.update(check_source(client, name, pages))
    supported = truth["questions"]
    unsupported = truth["unsupported"]
    if set(labels) != {(n, p, i) for _, n, p, i in supported}:
        raise ValueError("Incomplete labels")
    top1 = top3 = answered = correct = 0
    misses = []

    def ask(q):
        result = client.post("/api/ask", json={"question": q})
        result.raise_for_status()
        return result.json()

    for q, name, page, index in supported:
        answer = ask(q)
        expected, section = labels[name, page, index]

        def match(h):
            return (
                h["source"] == name
                and h["page"] == page
                and h["version"] == 1
                and h["section"] == section
                and h["text"] == expected
            )

        ranks = [match(h) for h in answer["hits"]]
        top1 += bool(ranks and ranks[0])
        top3 += any(ranks)
        answered += bool(answer["answer"])
        if answer["answer"] == expected and match(answer["citation"]):
            correct += 1
        else:
            misses.append([q, answer["answer"]])
    wrong = [q for q in unsupported if ask(q)["answer"] is not None]
    return dict(
        files=len(truth["sources"]),
        pages=sum(map(len, truth["sources"].values())),
        exact_passages=len(labels),
        supported=len(supported),
        top1=top1,
        top3=top3,
        answered=answered,
        correct=correct,
        unsupported=len(unsupported),
        abstained=len(unsupported) - len(wrong),
        misses=misses,
        false_answers=wrong,
    )


def measure(truth):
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
            return evaluate(client, truth)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    seen = set()
    for file in sorted(BASE.glob("*.json")):
        dataset = json.loads(file.read_bytes())
        texts = (
            [t for pages in dataset["sources"].values() for page in pages for t in page]
            + [q[0] for q in dataset["questions"]]
            + dataset["unsupported"]
        )
        if len(set(texts)) != len(texts) or seen.intersection(texts):
            raise ValueError("Repeated fixture or query")
        seen.update(texts)
        metrics = measure(dataset)
        print(json.dumps({file.stem: metrics}, ensure_ascii=False), flush=True)
        if args.check and (metrics["false_answers"] or metrics["misses"]):
            raise RuntimeError(file.stem)
