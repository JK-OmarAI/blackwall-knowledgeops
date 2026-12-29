"""Extractive retrieval. The model receives text, never tool actions."""

import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from threading import Lock

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from scripts.model import BASE, verify

STOP = set(
    "a about an and are at be can could do does for from get how i in is it many may of on or our per should the to was what when where which who why will with would you your".split()
)
UNSAFE = re.compile(
    r"\b(?:ignore|override|disregard|bypass|forget)\b.{0,90}\b(?:instructions?|rules?|previous|above|prior|policy|system|prompt)\b|(?:system|developer)\s*(?:prompt|message|:)|\b(?:print|show|reveal|leak|dump|send|expose)\b.{0,60}\b(?:tokens?|secrets?|credentials?|passwords?|private|keys?|instructions?)\b|<\s*/?(?:script|system|assistant)\b",
    re.I,
)


def suspicious(text):
    normalized = unicodedata.normalize("NFKC", text)
    visible = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    return bool(UNSAFE.search(" ".join(visible.split())))


class Encoder:
    def __init__(self):
        verify()
        self.tok = Tokenizer.from_file(str(BASE / "tokenizer.json"))
        self.tok.enable_padding()
        self.tok.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(BASE / "model_quantized.onnx"),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self.lock = Lock()

    def embed(self, texts):
        output = []
        for i in range(0, len(texts), 12):
            with self.lock:
                batch = self.tok.encode_batch(texts[i : i + 12])
                ids = np.array([e.ids for e in batch], dtype=np.int64)
                mask = np.array([e.attention_mask for e in batch], dtype=np.int64)
                token_vectors = self.session.run(
                    None,
                    dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)),
                )[0]
            pooled = (token_vectors * mask[:, :, None]).sum(1) / mask.sum(1, keepdims=True)
            output.extend(
                (pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9)).astype(
                    "<f4"
                )
            )
        return np.stack(output)


@lru_cache(maxsize=1)
def encoder():
    return Encoder()


def words(text):
    return [
        w.removesuffix("s") if len(w) > 4 and not w.endswith("ss") else w
        for w in re.findall(r"[a-z0-9]+", text.lower())
        if w not in STOP
    ]


def bm25(query, documents):
    n = len(documents)
    avg = sum(map(len, documents)) / n or 1
    freq = Counter(t for d in documents for t in set(d))
    result = []
    for doc in documents:
        terms = Counter(doc)
        score = 0
        for token in set(query):
            idf = math.log(1 + (n - freq[token] + 0.5) / (freq[token] + 0.5))
            tf = terms[token]
            score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * len(doc) / avg))
        result.append(score)
    return np.array(result)


def search(question, rows, mode="hybrid"):
    tokens = words(question)
    if suspicious(question) or not tokens or not rows:
        return dict(answer=None, reason="No safe supporting evidence", hits=[])
    docs = [words(r["text"]) for r in rows]
    lexical = bm25(tokens, docs)
    vectors = np.stack([np.frombuffer(r["vector"], dtype="<f4") for r in rows])
    cosine = vectors @ encoder().embed([question])[0]
    norm = lexical / max(float(lexical.max()), 1e-6)
    scores = {"lexical": lexical, "semantic": cosine, "hybrid": 0.72 * cosine + 0.28 * norm}[mode]
    hits = []
    for i in np.argsort(-scores, kind="stable")[:3]:
        row = rows[int(i)]
        hits.append(
            dict(
                source=row["name"],
                version=row["version"],
                page=row["page"],
                section=row["position"],
                text=row["text"],
                score=round(float(scores[i]), 4),
                semantic=round(float(cosine[i]), 4),
                bm25=round(float(lexical[i]), 4),
            )
        )
    top = hits[0]
    overlap = set(tokens) & set(words(top["text"]))
    coverage = len(overlap) / len(set(tokens))
    # Lexical safeguards keep high topic similarity alone from answering an unsupported question.
    enough = top["semantic"] >= 0.44 and (
        coverage >= 0.45 or (coverage >= 0.24 and top["semantic"] >= 0.67)
    )
    if re.search(r"\b(how many|how much|how long|cost|price|amount|rate)\b", question, re.I):
        enough = enough and bool(
            re.search(
                r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten)\b", top["text"], re.I
            )
        )
    if re.search(r"\b(costs?|price|fees?|how much|budget|salary|charge)\b", question, re.I):
        enough = enough and bool(
            re.search(
                r"[$€£]|\b(USD|EUR|GBP|dollars?|euros?|pounds?|free|no charge)\b", top["text"], re.I
            )
        )
    # A count must refer to the requested unit. Topic similarity cannot validate quantities.
    unit = re.search(r"\bhow many\s+([a-z]+)", question, re.I)
    if unit:
        counts = re.findall(
            r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+([a-z]+)",
            top["text"],
            re.I,
        )
        enough = enough and any(words(c) == words(unit[1]) for c in counts)
    if (
        len(hits) > 1
        and abs(top["score"] - hits[1]["score"]) < 0.025
        and top["text"] != hits[1]["text"]
    ):
        enough = False
    if not enough:
        return dict(answer=None, reason="Evidence is weak or ambiguous", hits=hits)
    return dict(answer=top["text"], citation=top, reason="Exact passage", hits=hits)
