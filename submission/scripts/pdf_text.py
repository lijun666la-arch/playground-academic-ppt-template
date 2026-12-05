"""Find source-deck text that is absent from the corresponding exported page."""
import re
import shutil
import subprocess
import unicodedata

from check_evidence import slide_shapes

HAN_SPAN = re.compile(r"[\u3400-\u9fff\U00020000-\U0002fa1f]{2,}")


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def pdf_pages(path):
    if shutil.which("pdftotext"):
        try:
            extracted = subprocess.run(
                ["pdftotext", "-layout", str(path), "-"],
                capture_output=True, check=True, timeout=30
            ).stdout.decode("utf-8")
            pages = extracted.split("\f")
            return pages[:-1] if pages[-1] == "" else pages, "pdftotext"
        except (OSError, UnicodeError, subprocess.SubprocessError):
            pass
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as exc:
        return None, f"PDF text extractor unavailable: {exc}"
    try:
        return [page.extract_text() or "" for page in PdfReader(path).pages], "pypdf"
    except (OSError, ValueError, PyPdfError) as exc:
        return None, f"{type(exc).__name__}: {exc}"



def planned_anchors(slide, page):
    qa = page.get("qa", {})
    explicit = qa.get("pdf_anchors", [])
    if not isinstance(explicit, list) or not all(isinstance(s, str) and s.strip() for s in explicit):
        raise ValueError("qa.pdf_anchors must contain nonempty strings")
    fields = []
    for shape in slide_shapes(slide.shapes):
        if shape.has_text_frame:
            fields.append(shape.text)
        if shape.has_table:
            fields.extend(cell.text for cell in shape.table.iter_cells())
    return list(dict.fromkeys([*explicit, *(anchor for text in fields for anchor in HAN_SPAN.findall(text))]))


def check_pdf_text(deck, plan, pdf, issue):
    expected = [
        planned_anchors(slide, page)
        for slide, page in zip(deck.slides, plan["pages"])
    ]
    if not any(expected):
        return {"method": None, "pages": []}
    pages, method = pdf_pages(pdf)
    report = []
    for i, anchors in enumerate(expected, 1):
        if not anchors:
            continue
        if pages is None or i > len(pages):
            issue("pdf_text_unverified", page=i, method=method)
            continue
        page = normalized(pages[i - 1])
        compact = re.sub(r"(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])", "", page)
        missing = [anchor for anchor in anchors if normalized(anchor) not in compact]
        report.append({"slide": i, "expected": anchors, "missing": missing})
        for anchor in missing:
            issue("pdf_anchor_missing", page=i, expected=anchor)
    return {"method": method, "pages": report}
