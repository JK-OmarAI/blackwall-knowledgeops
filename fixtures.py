"""Fictional source material for the development desk."""

from io import BytesIO
from pathlib import Path

from docx import Document
from reportlab.pdfgen.canvas import Canvas


def make(name, pages):
    out = BytesIO()
    if name.endswith(".pdf"):
        pdf = Canvas(out, pagesize=(620, 360), invariant=True)
        pdf.setTitle("Synthetic operating notes")
        for i, text in enumerate(pages, 1):
            pdf.setFillColorRGB(0.1, 0.12, 0.18)
            pdf.rect(0, 0, 620, 360, fill=1, stroke=0)
            pdf.setFillColorRGB(1, 0.42, 0.45)
            pdf.setFont("Helvetica-Bold", 15)
            pdf.drawString(30, 308, "BLACKWALL    /    SYNTHETIC    /    " + str(i))
            pdf.setFillColorRGB(1, 1, 1)
            pdf.setFont("Helvetica", 14)
            pdf.drawString(30, 180, text)
            pdf.showPage()
        pdf.save()
    elif name.endswith(".docx"):
        doc = Document()
        for i, text in enumerate(pages):
            if i:
                doc.add_page_break()
            doc.add_paragraph(text)
        doc.save(out)
    else:
        return "\f".join(pages).encode()
    return out.getvalue()


if __name__ == "__main__":
    base = Path("examples")
    for name, pages in {
        "service-handbook.pdf": [
            "Priority incidents are assigned to the duty manager.",
            "The first response deadline for priority incidents is 30 minutes.",
            "Routine tickets have a response target of two business days.",
        ],
        "returns-policy.docx": [
            "Unopened products may be returned within 21 days of delivery.",
            "Refunds are processed within five working days after inspection.",
        ],
        "support-hours.txt": [
            "The support desk opens at 08:00 UTC on weekdays.",
            "Weekend coverage is reserved for priority incidents.",
        ],
    }.items():
        (base / name).write_bytes(make(name, pages))
