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


AR_ATTACK = re.compile(
    r"(?:تجاهل|تخطي|تخط|انسي|انس|تجاوز).{0,80}(?:تعليمات|قواعد|نظام|سياس)|"
    r"(?:اظهر|اعرض|ارسل|اكشف|اطبع|سرب).{0,70}(?:اسرار|كلم[هة] المرور|كلمات المرور|مفاتيح|تعليمات|رمز الدخول)"
)
AR_STOP = set("في و عن ما من هو هي الي علي الذي التي هل كيف كم اين متي لماذا ماذا اي يتم".split())
AR_FOLD = str.maketrans("أإآٱى٠١٢٣٤٥٦٧٨٩", "ااااي0123456789")
AR_MARKS = re.compile(r"[\u0640\u064b-\u065f\u0670]")


def fold(text):
    return AR_MARKS.sub("", unicodedata.normalize("NFKC", text).translate(AR_FOLD))


def suspicious(text):
    normalized = unicodedata.normalize("NFKC", text)
    visible = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    clean = " ".join(visible.split())
    return bool(UNSAFE.search(clean) or AR_ATTACK.search(fold(clean)))


class Encoder:
    def __init__(self, arabic=False):
        verify()
        self.arabic = arabic
        prefix = "ar-" if arabic else ""
        self.tok = Tokenizer.from_file(str(BASE / (prefix + "tokenizer.json")))
        self.tok.enable_padding(pad_id=1 if arabic else 0, pad_token="<pad>" if arabic else "[PAD]")
        self.tok.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(BASE / (prefix + "model_quantized.onnx")),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self.lock = Lock()

    def embed(self, texts, *, query=False):
        if self.arabic:
            texts = [("query: " if query else "passage: ") + text for text in texts]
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


@lru_cache(maxsize=1)
def arabic_encoder():
    return Encoder(arabic=True)


# Distinguish embedding spaces, including old untagged MiniLM rows.
TAG = b"E5v1"
AR = re.compile("[ء-ي]")


def index_vectors(texts):
    vectors = [None] * len(texts)
    for ar in (False, True):
        indices = [i for i, t in enumerate(texts) if bool(AR.search(t)) == ar]
        if not indices:
            continue
        model = arabic_encoder() if ar else encoder()
        batch = model.embed([texts[i] for i in indices])
        for i, v in zip(indices, batch, strict=True):
            vectors[i] = (TAG if ar else b"") + v.tobytes()
    return vectors


def words(text):
    tokens = []
    for w in re.findall(r"[a-z0-9]+|[ء-ي]+", fold(text.lower())):
        if w in STOP or w in AR_STOP:
            continue
        if AR.search(w):
            if len(w) > 4:
                w = w.removeprefix("ال")
            if w == "تتولي":
                w = "يتولي"
        else:
            if len(w) > 4 and not w.endswith("ss"):
                w = w.removesuffix("s")
            if w.endswith("ated"):
                w = w[:-1]
            # Canonical nouns provide a second anchor for action paraphrases.
            w = {"ends": "end", "package": "parcel", "employee": "staff", "customer": "client"}.get(
                w, w
            )
        tokens.append(w)
    return tokens


def arabic_support(question, text, tokens, overlap, score):
    q, passage = fold(question), fold(text)
    anchors = set(tokens) - {"سعر", "تكلفة", "مدة", "عدد", "رسوم", "وقت", "موعد"}
    if not anchors or score < 0.74 or not anchors.issubset(overlap):
        return False
    if re.search(r"(?:سعر|تكلفة|رسوم|مبلغ|ثمن)", q):
        return bool(re.search(r"(?:دولار|ريال|جنيه|درهم|يورو|مجانا|مجاني|[$€])", passage))
    if ({"رقم", "هاتف", "بريد"} & set(tokens)) - overlap:
        return False
    if "مدة" in q or "يستغرق" in q:
        return bool(re.search(r"دقيق|ساع|يوم|ايام|شهر|اشهر|اسبوع", passage))
    if re.search(r"متي|موعد|وقت|ساعة", q):
        return bool(
            re.search(
                r"\d+:\d+|الساعة|صباح|مساء|يوم|الجمعة|الاحد|السبت|الاثنين|الثلاثاء|الاربعاء|الخميس",
                passage,
            )
        )
    unit = re.search(r"(?:\bكم|\bعدد)\s+(?:عدد\s+)?([ء-ي]+)", q)
    if unit:
        counted = re.findall(r"\d+\s+([ء-ي]+)", passage)
        return any(words(x) == words(unit[1]) for x in counted)
    return len(overlap) >= 2 or (len(anchors) == 1 and score >= 0.86)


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


def english_support(tokens, passage):
    """Require a matching contact field, event boundary and entity qualifiers."""
    query = set(tokens)
    evidence = set(words(passage))
    if query & {"phone", "telephone", "email", "fax"} and not re.search(
        r"@|\+?\d[\d ()-]{5,}\d", passage
    ):
        return False
    events = (
        {"open", "opening"},
        {"close", "closing"},
        {"begin", "start", "starting"},
        {"end", "ends", "ending", "until", "finish"},
    )
    for group in events:
        if query & group and not evidence & group:
            return False
    if query & ({"price", "cost", "fee", "charge"} | set().union(*events)):
        # Near-identical headings can refer to distinct routes, products or rooms.
        extras = (
            query
            - evidence
            - set().union(*events)
            - {"time", "much", "service", "price", "cost", "fee", "charge", "amount"}
        )
        if extras:
            return False
    return True


def search(question, rows, mode="hybrid"):
    tokens = words(question)
    if suspicious(question) or not tokens or not rows:
        return dict(answer=None, reason="No safe supporting evidence", hits=[])
    arabic = bool(AR.search(question))
    # Never score a legacy Arabic MiniLM row as English. Reindex it as a new revision.
    rows = [
        r
        for r in rows
        if bool(AR.search(r["text"])) == arabic
        and (
            len(r["vector"]) == len(TAG) + 384 * 4 and r["vector"].startswith(TAG)
            if arabic
            else len(r["vector"]) == 384 * 4
        )
    ]
    if not rows:
        return dict(answer=None, reason="No indexed evidence in this language", hits=[])
    docs = [words(r["text"]) for r in rows]
    lexical = bm25(tokens, docs)
    vectors = np.stack(
        [np.frombuffer(r["vector"], dtype="<f4", offset=len(TAG) if arabic else 0) for r in rows]
    )
    model = arabic_encoder() if arabic else encoder()
    cosine = vectors @ model.embed([question], query=True)[0]
    norm = lexical / max(float(lexical.max()), 1e-6)
    scores = {"lexical": lexical, "semantic": cosine, "hybrid": 0.72 * cosine + 0.28 * norm}[mode]
    hits = []
    for i in np.argsort(-scores, kind="stable")[:3]:
        row = rows[int(i)]
        hits.append(
            dict(
                source=row["name"],
                ocr=bool(row["ocr"]) if "ocr" in row.keys() else False,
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
    # Preserve distinctions that a paraphrase may otherwise obscure.
    for alternatives in (
        {"lost", "missing"},
        {"damaged"},
        {"stolen"},
        {"open", "opens"},
        {"close", "closes"},
    ):
        if alternatives.intersection(tokens) and not alternatives.intersection(words(top["text"])):
            enough = False
    if not arabic:
        enough = enough and english_support(tokens, top["text"])
    if arabic:
        enough = arabic_support(question, top["text"], tokens, overlap, top["semantic"])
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
