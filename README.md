# BLACKWALL KnowledgeOps

[العربية](README.ar.md) · [Screen recording](docs/demo.mp4) · [Gallery](docs/gallery.md) · [Verification](docs/verification.md) · [CI](https://github.com/JK-OmarAI/blackwall-knowledgeops/actions)

A private evidence desk for policy and operations teams. Upload documents including scanned PDFs, ask a question, open the exact page and roll back a source revision. This **local extractive RAG** system constructs its answer by selecting a passage. It does not synthesize prose or execute instructions inside documents.

Synthetic portfolio implementation for two pre-provisioned workspaces. English and Arabic retrieval with [separate evaluations](docs/bilingual-results.json). No hosted AI service, subscription or model API key.

<picture>
  <source media="(max-width: 950px)" srcset="docs/mobile.png">
  <img src="docs/desk.png" alt="KnowledgeOps · actual browser capture">
</picture>

## Start

From a fresh checkout with Python 3.11 and Docker Compose v2, generate two independent keys once and build the image.

```sh
python scripts/setup.py
docker compose up -d --build --wait
```

Open [localhost:8190](http://127.0.0.1:8190). Unlock with `TEAM_A_KEY` from the generated `.env`. Keep that file private. The first build downloads public packages and a pinned [Apache-2.0 MiniLM conversion](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9). The build also loads [multilingual E5 small](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78) for Arabic. [Setup](scripts/model.py) also verifies the pinned [Tesseract Arabic and English data](https://github.com/tesseract-ocr/tessdata_best/tree/e12c65a915945e4c28e237a9b52bc4a8f39a0cec) alongside both encoders. Allow about 187 MB for model assets. Serving runs locally on the CPU.

1. Add the three files in [examples](examples). Ask “What is the first response deadline for priority incidents?” The quoted answer links to page 2 of the service handbook.
2. Try “What is the annual budget for training?” against these examples. The desk should abstain.
3. Upload a changed file with the same name. In **Manage versions**, select the prior version or archive the current one. A newer upload must match the latest stored revision. The same active content reopens its existing receipt.
4. Lock the desk and use `TEAM_B_KEY`. Its index starts empty. Never exchange the two slots when rotating credentials. Stop with `docker compose down` to retain the local volume.

## Retrieval and citations

The tokenizer supplies up to 256 tokens per segment. Both encoders build 384-dimensional mean-pooled unit vectors. Hybrid score = 0.72 × cosine similarity + 0.28 × per-query maximum-normalized BM25. The desk returns three candidates separately from the answer. A score is not a probability. Weak similarity, missing lexical support, ambiguous ranks, unsupported numeric units and suspicious instructions can suppress an answer. [Decision logic](engine.py) is deterministic.

PDF numbers are physical text-extraction pages. DOCX uses explicit manual page breaks, TXT uses form feed. An unpaginated document has one logical page. A citation identifies filename, version, page and segment. Text is whitespace-normalized. The detail panel shows the indexed text, not a facsimile. Arabic PDF extraction supports a text layer with positional Arabic glyph forms. Pages with uncertain character order can be rejected. Pages without text use offline Arabic and English OCR. Review the original scan before relying on an OCR citation. Up to eight scanned pages per file. Low-confidence or mixed Arabic and numeric recognition can reject the entire update. [Scan evaluation](docs/verification.md#local-ocr). [PDF results and limits](docs/verification.md) · [Arabic sample](evaluation/pdf/ports.pdf). Long documents with dense tables, headers and wrapped paragraphs can split poorly.

## Workflow

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/workflow-mobile.png">
  <img src="docs/visual-architecture/workflow-dark.png" alt="Workflow and failure paths">
</picture>

[Diagram JSON](docs/visual-architecture/diagram.json) · [Source trace](docs/visual-architecture/SOURCES.md) · [Workflow SVG](docs/visual-architecture/workflow-dark.svg)

## System architecture

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/architecture-mobile.png">
  <img src="docs/visual-architecture/architecture.png" alt="System architecture">
</picture>

[Architecture SVG](docs/visual-architecture/architecture.svg) · [Mobile layouts and portfolio](docs/gallery.md)

## API

Use JSON and `Authorization: Bearer <workspace key>`. Never put the key in the URL. Each request derives the workspace from its credential.

| Method | Body or result |
|---|---|
| GET `/api/sources` | Revisions with digest, page count, segment count and active flag. |
| POST `/api/sources` | `{"name":"guide.txt","content":"<base64>","expected":0}`. Use the latest version number for an update. |
| POST `/api/ask` | `{"question":"When does the desk open?"}` returns a quote or null, reason, candidates and optional citation. |
| GET `/api/page?name=guide.txt&version=1&page=1` | Indexed text and segment numbers under the resolved identity. |
| POST `/api/select` | `{"name":"guide.txt","expected":1,"version":0}`. Expected is the active version or 0. Target 0 archives. Positive targets reactivate. |

On 409 reload source history before resubmitting. On 429 or 503 retry after backoff. A 422 requires a corrected source or input. Bounds are 3 MiB per file, 60 pages, 120,000 extracted characters, 350 segments per version and 15,000 retained segments per workspace.

## Language and upgrades

A passage with Arabic letters uses multilingual E5 with passage and query prefixes. Other passages use MiniLM. BM25 normalizes Arabic diacritics, digit forms and common letter variants. The answer preserves the indexed text. Match question and source language. A mixed passage is routed to Arabic. No translation or cross-language retrieval is assumed. The interface uses automatic text direction.

Run the model setup again or rebuild the container. Existing English vectors remain usable. Archive old Arabic sources and upload the original files again using their latest revision numbers. Old untagged Arabic vectors are excluded from retrieval. An active digest replay cannot rebuild them. Keep a backup of the original volume and use it with the prior release for rollback.

## Test and host-only run

Activate a new Python 3.11 virtual environment. From repository root run

```sh
python -m pip install --only-binary=:all: -r requirements-test.txt
python scripts/model.py
python -m pip check
ruff check .
ruff format --check .
node --check web/app.js
python -m pytest -q
python evaluate.py
python evaluate.py confirmation.json
python evaluate.py --check
python pdf_eval.py --check
python scan_eval.py --check
```

For host operation export the generated keys in the process environment and run `python -m uvicorn main:app --host 127.0.0.1 --port 8190 --no-access-log --ws none`. The default data folder is `data/`. Use `DATA_DIR` to isolate a separate instance.

[Measured results, threat model and recovery](docs/verification.md) · [JSON metrics](docs/results.json) · [OFL fonts](web/fonts). BLACKWALL v1.1.0 · JK.

## Scan review

[OCR architecture](docs/visual-architecture/scan-routing.svg) · [Measured limitations](docs/verification.md#scan-review-v2). A rejected upload now identifies uncertain physical pages in the review dialog when recognition completes. Compare with the original, then resubmit a corrected PDF under the same filename. No partial index or server-side retention of the rejected scan. Run `python challenge.py --check` with local models installed. The earlier Arabic omission now triggers review. On [12 new synthetic pages](docs/verification.md#coverage-check), four matched exactly and eight needed review, including all six Arabic pages. Check the source before acting on an answer.

<picture>
  <source media="(max-width: 950px)" srcset="docs/visual-architecture/scan-routing-mobile.png">
  <img src="docs/visual-architecture/scan-routing.png" alt="OCR review">
</picture>
