# Evidence and limits

Local Python 3.11, CPU-only ONNX, synthetic English and Arabic documents. Use the commands in [the README](../README.md). [Raw counts](results.json) include failures. The cases are authored in this project. They do not constitute external certification or a customer accuracy estimate.

## Earlier English baseline

[Development examples](../examples) use service and returns material. During development, [evaluation.json](../evaluation.json) exposed a heading merged with PDF text and a currency question answered with a storage count. It became a regression set. Its numbers are excluded from the results below.

[holdout.json](../holdout.json) contains five different synthetic sources and 25 questions. [The evaluator](../evaluate.py) constructs real PDF, DOCX and TXT files, ingests them through the API into a temporary empty index and measures against separately specified document, page and exact passage labels. It does not pass the answers to the retriever. Top-k is the fraction of 15 supported questions where the labelled passage occurs in the first k results. Citation precision requires the answer text, source, version and page to match the label. Abstention is evaluated separately.

| Stage | Text top 1 / 3 | Dense top 1 / 3 | Hybrid top 1 / 3 | Correct citations / answered | Supported answered | Correct refusals |
|---|---|---|---|---|---|---|
| First holdout run | 14 / 14 | 15 / 15 | 15 / 15 | 14/14 | 14/15 | 9/10 |
| Same set after unit check | 14 / 14 | 15 / 15 | 15 / 15 | 14/14 | 14/15 | 10/10 |
| Fresh confirmation, 9 supported | 9 / 9 | 9 / 9 | 9 / 9 | 9/9 | 9/9 | 6/6 |

The first run cited booking duration for an unsupported seat count. A count now requires a matching unit. This conservative rule also rejects some valid paraphrases and multiword units. The first set became regression data after that change. The question about missing packages still retrieved the right passage but failed the evidence check. [confirmation.json](../confirmation.json) was created separately after the fix, without changing the algorithm again. The small samples show no measured hybrid advantage over semantic alone.

## Bilingual evaluation

Run `python evaluate.py --check` to create a separate temporary index per set. [Raw results](bilingual-results.json) preserve the initial errors. The earlier results above are historical.

| Synthetic set | Hybrid top 1 | Exact citations / supported | Correct refusals |
|---|---:|---:|---:|
| English holdout after repair | 15/15 | 15/15 | 10/10 |
| English confirmation rerun | 9/9 | 9/9 | 6/6 |
| [New English](../test-en.json) | 12/12 | 12/12 | 8/8 |
| [New Arabic](../test-ar.json) first run | 12/12 | 12/12 | 6/8 |
| Arabic regression after stricter matching | 12/12 | 12/12 | 8/8 |
| [Fresh Arabic](../audit-ar.json) | 6/6 | 6/6 | 4/4 |
| [Fresh English](../audit-en.json) | 6/6 | 6/6 | 4/4 |

The lost parcels query had no lexical match. Canonical nouns and verb inflections restore two anchors while checking for a different parcel condition. In Arabic the first rule accepted opening hours for closing time and exception requests for leave requests. All Arabic content anchors must now match. This may over-abstain on synonyms and inflected words. The last two sets were created after the fixes. These are small, self-authored probes. English includes PDF, DOCX and TXT. Arabic uses DOCX and TXT. Arabic PDFs are evaluated separately below. Dialect and mixed-language coverage are unmeasured.

## Verification and security

- 28 local tests cover all three loaders, citation-to-page lookup, blocked input, invalid archives, user isolation across a shared filename, oversized bodies, English and Arabic injection patterns against questions and uploads, stale version races, duplicate activation, rollback, failure isolation, restart and key rotation.
- Injection controls include Unicode normalization, pattern rejection, plain text rendering, extractive answers and no autonomous actions. A filter can miss obfuscation or flag harmless text. Retrieved text may be erroneous or hostile. Review the cited page before acting. The model has no access to credentials or external tools.
- Per-key SQLite files prevent cross-index search within this app. Keys are shared credentials with no per-person audit or SSO. A filesystem administrator can read both indexes. Local SQLite holds unencrypted text, versions and vectors. The browser keeps chat in memory only and each question is searched independently.
- Limits include text parsing in the server process, linear scoring, limited scan recognition and finite representation length. The Docker memory cap and input checks reduce exposure but cannot isolate all untrusted PDFs. Keep loopback binding and use synthetic inputs. For a real deployment require identity management, hardened parsing workers, encryption, retention, rate limits and a larger independently labelled evaluation.
- For a bad revision reactivate the prior version. For infrastructure recovery stop writes and snapshot the entire data volume, including SQLite sidecars. Restore with the matching revision into a separate location and check both identities and page references. Reindex before changing encoder weights. No live deployment, physical phone test or customer data.

## PDF evaluation

The [runner](../pdf_eval.py) submits actual [PDF files](../evaluation/pdf) to the API. Every page contains two passages. A fresh index holds all files of one set. The evaluator compares each extracted page with its ordered labels before retrieval and checks exact text, file, version, page and position. No file is synthesized from the expected answer during a test. Run `python pdf_eval.py --check` from the root.

| Stage | Language | Correct citations / supported | Correct abstentions |
|---|---|---:|---:|
| First expanded run | Arabic | 33/36 | 18/18 |
| First expanded run | English | 36/36 | 11/18 |
| First follow-up | Arabic | 12/12 | 6/6 |
| First follow-up | English | 11/12 | 6/6 |
| Fresh final check | Arabic | 6/6 | 3/3 |
| Fresh final check | English | 6/6 | 3/3 |

[Raw runs](pdf-results.json) retain the errors. The final regression pass across all three sets per language verified 54/54 exact passages, 54/54 top hits, 54/54 citations and 27/27 refusals in each language. The expanded and follow-up sets informed fixes. Only the last two files were new after the final change. Short authored questions often reuse the wording of the documents. These numbers cannot predict performance on customer data.

The old parser reversed some digits and split words in visual RTL text. The current path uses pypdf layout lines, detects positional forms, keeps identifiers and times intact and expands ligatures. Ambiguous direction fails closed. Contact fields, entity qualifiers and event boundaries help distinguish similar passages. A missed English end time in the follow-up motivated normalizing the short verb form. The refusal thresholds can still reject paraphrases.

The synthetic PDFs were printed with Chromium using [Cairo](../evaluation/Cairo-OFL.txt) on a single-column layout. The 54 pages were rendered with Poppler for visual inspection. This text-layer test does not establish OCR, arbitrary reading order, multi-column or table support is inferred. Archive and re-upload previously indexed PDFs after upgrading. Old active digests replay their original results.

## Local OCR

Run `python scripts/model.py` during installation, then `python scan_eval.py --check` offline. English and Arabic trained data come from [tessdata_best](https://github.com/tesseract-ocr/tessdata_best/tree/e12c65a915945e4c28e237a9b52bc4a8f39a0cec) under Apache-2.0. The isolated [worker](../ocr_worker.py) uses PDFium, Pillow and Tesseract. Pages go through pipes. The child receives a restricted environment and has a 45-second wall timeout, raster size limit and an eight-page scan budget. Linux adds CPU and address-space limits. This is process separation, not a security sandbox. A PDF can contain misleading native text over an image. Only pages without extracted text trigger OCR. Keep a trusted copy of each source.

One failed page rejects the revision. This includes blank pages, uncertain recognition, suspicious symbols and Arabic recognized alongside digits or Latin characters. A single-line retry uses a tight crop only for a continuous text band. No human transcription is substituted. Hits include an OCR flag and citations prompt comparison with the original. Recognition and injection checks can still miss errors. Never rely on this feature alone for amounts, dates or identifiers.

### Measured scan cases

[Image-only PDFs and expected text](../evaluation/scans) · [Per-file results](scan-results.json). These are synthetic grayscale JPEG scans printed from browser-rendered text, with one short line per page. The evaluator checks for absence of a text layer, uploads through the real API, reads back indexed text, tests duplicate handling and compares answers and physical page references. Character edits use Levenshtein distance against whitespace-normalized indexed passages. Tests require exact passage and answer matches, correct top results and correct abstention.

| Language | Exact pages | Exact cited answers | Correct refusals |
|---|---:|---:|---:|
| Arabic | 14/14 | 14/14 | 8/8 |
| English | 14/14 | 14/14 | 8/8 |

Calibration included an Arabic word misread with an angle bracket on campus page 2. The release rejects such a reading and retries eligible isolated lines. The first six files informed changes. Only clinic.pdf and cinema.pdf were generated after that change, with two supported queries and one unsupported query per language. The other six are regression evidence. The small controlled set does not estimate performance on real scans.

Separate stress inputs are outside those totals. The three-page scan-nature.pdf includes Arabic-Indic times that were misread during development. Its revision is rejected for review. The English scan-planets.pdf exercises multi-line text and mixed native/scan page ordering. Portrait forms, tables, blur, skew and handwriting need separate evaluation.

## Scan review V2

Historical comparison through b6187e0. See [the coverage check](#coverage-check) for the current candidate.

[Outcome by file](challenge.json) compares the same image-only PDFs against 2e2fba0 and the candidate. Each page contains two synthetic lines. Match means exact text after joining normalized whitespace. Review is separate from a correct reading. The bundles reuse the individual pages and do not inflate totals.

| Single-page PDFs | Exact before / after | Incorrect accepted before / after | Review before / after |
|---|---|---|---|
| Challenge Arabic | 1 / 1 | 2 / 0 | 3 / 5 |
| Challenge English | 3 / 3 | 1 / 0 | 2 / 3 |
| Separate Arabic | 0 / 0 | 1 / 1 | 3 / 3 |
| Separate English | 3 / 3 | 1 / 0 | 0 / 1 |

[evaluation/challenge](../evaluation/challenge) was frozen before comparison, then used to calibrate contrast. Cases 0–5 cover clear type, 1.25 px blur, mixed numerals or identifiers, +2° rotation, −3° with 2.4 px blur and mixed codes. [Confirmation](../evaluation/confirmation) was generated separately after the last rule change. Its cases cover clear type, 2.6 px blur, mixed identifiers and −2.5° rotation. Both use a Chromium raster at 2x with Arial and synthetic JPEG PDFs. The secondary set is small. In particular the Arabic ar0 text was accepted incorrectly by both revisions. This does not establish general OCR accuracy. No model weights changed.

The original eight-file regression still scored 28 exact pages and citations, with 16 correct refusals. Both new six-page bundles were held. The two four-page confirmation bundles were held, including one English bundle previously accepted with an error. Numbering is physical and starts at one. A timeout or parser failure may require whole-document review. No review queue stores the upload.

The API runs the native PDF reader and OCR in separate, restricted-environment processes with 45 seconds per stage, a 3 MiB input cap and Linux CPU and address-space limits. A low grayscale range (under 175) or inconsistent multi-line reading at 95% scale triggers review. Two readings can agree on a mistake. Process separation is not an OS security sandbox. Windows lacks the Linux resource ceilings. For hostile inputs use a dedicated unprivileged, network-denied worker/container without workspace mounts, with independent memory and CPU quotas. This deployment boundary was not tested. Existing digests replay existing results. To re-evaluate, archive and re-upload the affected file. Roll back the application to 2e2fba0, retaining each workspace database.

Windows regression run on 2026-12-30 passed 34 Python tests against a baseline of 31. The new challenge check compares observed statuses to the recorded file, including the remaining wrong reading. Passing that check does not imply perfect recognition.

## Coverage check

A two-line Arabic PDF returned only the first line with high word confidence. Agreement at two scales did not help because the worker treated its output as a single line. The new worker checks the original raster after every accepted reading, including a crop retry. It compares nonempty text lines against distinct horizontal foreground bands at least three pixels high, ignoring a near-solid rule touching the top edge. If more bands are present than recognized lines, review the whole revision. The old index stays active. This language-independent signal can overflag graphics or separated marks. Touching lines, faint text and wrong words on a complete line can still evade it.

Run **python challenge.py --check** after local model setup. [Paired results](challenge.json) preserve prior values and add the gate results. A wrong acceptance now fails the check even if recorded. OCR depends on the platform and model files. Investigate any difference before changing the expected results.

| Synthetic single pages | Exact b6187e0 → now | Incorrect accepted | Review |
|---|---|---|---|
| Prior challenge, 12 | 4 → 4 | 0 → 0 | 8 → 8 |
| Former confirmation, 8 | 3 → 3 | 1 → 0 | 4 → 5 |
| New Arabic, 6 | 0 → 0 | 1 → 0 | 5 → 6 |
| New English, 6 | 4 → 4 | 0 → 0 | 2 → 2 |

The former confirmation case is a regression test now. It did not count as independent evidence for this fix. [New fixtures](../evaluation/independent) were created after the worker was frozen. None of the lines occur in the two prior groups. New two- and three-line documents use 34 px Arial, Chromium 2× raster and grayscale JPEG PDFs, including blur, rotations, identifiers and numerals. Both revisions used the same bytes. Bundles reuse the singles and are excluded from the counts. All six bundles required review. No training, lookup of fixture names or access to the answer key occurs in the worker. The change improves omission detection with more manual work, without increasing exact recognitions. No general accuracy claim follows. No schema change. Reverting to b6187e0 removes this additional check. Recheck existing OCR citations against originals.
