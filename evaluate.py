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
            first += bool(match and match[0])
            top3 += any(match)
            if mode == "hybrid":
                answered += bool(r["answer"])
                valid = (
                    r["answer"] == expected
                    and bool(match)
                    and match[0]
                    and r["citation"]["version"] == 1
                )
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


def isolated(manifest):
    with TemporaryDirectory() as d:
        os.environ.update(
            TEAM_A_KEY=secrets.token_hex(32), TEAM_B_KEY=secrets.token_hex(32), DATA_DIR=d
        )
        with TestClient(
            app, headers={"Authorization": "Bearer " + os.environ["TEAM_A_KEY"]}
        ) as client:
            return run(client, manifest)


def regression():
    names = ["holdout", "confirmation", "test-en", "test-ar", "audit-en", "audit-ar"]
    seen = set()
    for name in names:
        file = name + ".json"
        truth = json.loads(Path(file).read_bytes())
        items = (
            {t for pages in truth["corpus"].values() for t in pages}
            | {q[0] for q in truth["queries"]}
            | set(truth["unanswerable"])
        )
        if seen.intersection(items):
            raise ValueError("Repeated evidence or query across evaluation sets")
        seen.update(items)
        m = isolated(file)
        print(name, json.dumps(m))
        expected = len(truth["queries"])
        if not (
            m["correct_citations"]
            == m["answers_on_supported"]
            == m["retrieval"]["hybrid"]["top1"]
            == expected
            > 0
            and m["abstained_correctly"] == len(truth["unanswerable"]) > 0
        ):
            raise RuntimeError("Grounding regression in " + name)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--check"]:
        regression()
    else:
        print(json.dumps(isolated(sys.argv[1] if len(sys.argv) > 1 else "holdout.json"), indent=2))
