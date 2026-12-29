# Evidence and limits

Local Python 3.11, CPU-only ONNX, synthetic English documents. Use the commands in [the README](../README.md). [Raw counts](results.json) include failures. The cases are authored in this project. They do not constitute external certification or a customer accuracy estimate.

## Measurement

[Development examples](../examples) use service and returns material. During development, [evaluation.json](../evaluation.json) exposed a heading merged with PDF text and a currency question answered with a storage count. It became a regression set. Its numbers are excluded from the results below.

[holdout.json](../holdout.json) contains five different synthetic sources and 25 questions. [The evaluator](../evaluate.py) constructs real PDF, DOCX and TXT files, ingests them through the API into a temporary empty index and measures against separately specified document, page and exact passage labels. It does not pass the answers to the retriever. Top-k is the fraction of 15 supported questions where the labelled passage occurs in the first k results. Citation precision requires the answer text, source, version and page to match the label. Abstention is evaluated separately.

| Stage | Text top 1 / 3 | Dense top 1 / 3 | Hybrid top 1 / 3 | Correct citations / answered | Supported answered | Correct refusals |
|---|---|---|---|---|---|---|
| First holdout run | 14 / 14 | 15 / 15 | 15 / 15 | 14/14 | 14/15 | 9/10 |
| Same set after unit check | 14 / 14 | 15 / 15 | 15 / 15 | 14/14 | 14/15 | 10/10 |
| Fresh confirmation, 9 supported | 9 / 9 | 9 / 9 | 9 / 9 | 9/9 | 9/9 | 6/6 |

The first run cited booking duration for an unsupported seat count. A count now requires a matching unit. This conservative rule also rejects some valid paraphrases and multiword units. The first set became regression data after that change. The question about missing packages still retrieved the right passage but failed the evidence check. [confirmation.json](../confirmation.json) was created separately after the fix, without changing the algorithm again. The small samples show no measured hybrid advantage over semantic alone.

## Verification and security

- 20 local tests cover all three loaders, citation-to-page lookup, blocked input, invalid archives, user isolation across a shared filename, oversized bodies, six injection patterns against questions and uploads, stale version races, duplicate activation, rollback, failure isolation, restart and key rotation.
- Injection controls include Unicode normalization, pattern rejection, plain text rendering, extractive answers and no autonomous actions. A filter can miss obfuscation or flag harmless text. Retrieved text may be erroneous or hostile. Review the cited page before acting. The model has no access to credentials or external tools.
- Per-key SQLite files prevent cross-index search within this app. Keys are shared credentials with no per-person audit or SSO. A filesystem administrator can read both indexes. Local SQLite holds unencrypted text, versions and vectors. The browser keeps chat in memory only and each question is searched independently.
- Limits include synchronous parsing in the server process, linear scoring, no OCR and finite representation length. The Docker memory cap and input checks reduce exposure but cannot isolate all untrusted PDFs. Keep loopback binding and use synthetic inputs. For a real deployment require identity management, hardened parsing workers, encryption, retention, rate limits and a larger independently labelled evaluation.
- For a bad revision reactivate the prior version. For infrastructure recovery stop writes and snapshot the entire data volume, including SQLite sidecars. Restore with the matching revision into a separate location and check both identities and page references. Reindex before changing encoder weights. No live deployment, physical phone test or customer data.
