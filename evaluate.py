"""Independent relevance labels. A missing answer counts against citation coverage."""

import base64
import json
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from fixtures import make
from main import app, retrieve


def run(client, manifest):
    truth = json.loads(Path(manifest).read_bytes())
    for name, pages in truth["corpus"].items():
        r = client.post(
            "/api/sources",
            json=dict(name=name, content=base64.b64encode(make(name, pages)).decode(), expected=0),
        )
        r.raise_for_status()
    metrics = {}
    for mode in ["lexical", "semantic", "hybrid"]:
        first = top3 = correct = answered = 0
        failures = []
        for q, name, page in truth["queries"]:
            expected = truth["corpus"][name][page - 1]
            r = retrieve(0, q, mode)
            match = [
                h["source"] == name.lower() and h["page"] == page and h["text"] == expected
                for h in r["hits"]
            ]
            first += match[0]
            top3 += any(match)
            if mode == "hybrid":
                answered += bool(r["answer"])
                valid = r["answer"] == expected and match[0] and r["citation"]["version"] == 1
                correct += valid
                if not valid:
                    failures.append({"question": q, "result": r["answer"]})
        metrics[mode] = dict(top1=first, top3=top3, queries=len(truth["queries"]))
    wrong = [q for q in truth["unanswerable"] if retrieve(0, q)["answer"]]
    return dict(
        retrieval=metrics,
        correct_citations=correct,
        answers_on_supported=answered,
        unsupported=len(truth["unanswerable"]),
        false_answers=wrong,
        misses=failures,
        abstained_correctly=len(truth["unanswerable"]) - len(wrong),
    )


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        os.environ.update(
            TEAM_A_KEY=secrets.token_hex(32), TEAM_B_KEY=secrets.token_hex(32), DATA_DIR=d
        )
        with TestClient(
            app, headers={"Authorization": "Bearer " + os.environ["TEAM_A_KEY"]}
        ) as client:
            import sys

            print(
                json.dumps(
                    run(client, sys.argv[1] if len(sys.argv) > 1 else "holdout.json"), indent=2
                )
            )
