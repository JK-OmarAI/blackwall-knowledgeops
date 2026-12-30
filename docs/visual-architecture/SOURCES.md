# Implementation trace

[diagram.json](diagram.json) defines the dark workflow, architecture and social view. The mobile arrangement reads the same nodes vertically. Editable SVG and high-resolution PNG are included. Numeric references resolve from the repository root.

1. [Boundary](../../guard.py) resolves the bearer key before API processing. [Database selection](../../main.py) derives from that identity, including version and page queries.
2. [Read](../../parse.py) preserves PDF pages and explicit page separators. [Encoder](../../engine.py) verifies MiniLM (the English path illustrated) and multilingual E5 (Arabic) and embeds normalized text. [Index](../../main.py) checks a digest, revision and capacity inside a transaction. Unreadable files or flagged instructions do not replace the current source.
3. [Retrieve](../../main.py) takes only active passages. [Search](../../engine.py) ranks using normalized BM25 and cosine similarity and withholds unsupported answers. A query has its own evidence snapshot.
4. [Browser](../../web/app.js) opens the cited version, page and passage. Old versions remain accessible to their owner even after archival.

Arabic PDF inputs use `pdf_text` and `arabic_line` in [parse.py](../../parse.py) before segmentation. Ambiguous lines follow the existing rejection branch. [PDF checks](../../pdf_eval.py) verify the returned page and segment.

The PDF reader routes pages without text to the [offline OCR process](../../ocr_worker.py). A failed, oversized or uncertain scan follows the unreadable-document branch before indexing. The successful path stores OCR attribution per version and page. [Test](../../scan_eval.py).

[Scan routing](scan-routing.svg) supplements the English text path. parse.isolated invokes parse.py for native extraction and ocr_worker.py for scans. main.py rejects ambiguous revisions before indexing. web/app.js opens the numbered review dialog. engine.py routes embeddings by script. The accepted path stores source, version and physical pages.

## Narrow screens

The README selects a vertical diagram up to 950 CSS pixels. The editable SVGs below follow the same service boundaries. Render each at 3× with a browser using the SVG viewBox. Keep the desktop version above that breakpoint.

[scan-routing](scan-routing-mobile.svg)
