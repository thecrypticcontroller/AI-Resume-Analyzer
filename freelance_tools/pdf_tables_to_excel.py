#!/usr/bin/env python3
"""Extract tables from a text-based PDF into an Excel workbook (one sheet per table).

  python pdf_tables_to_excel.py input.pdf output.xlsx [--pages 1-3,5]

Requires: pdfplumber, openpyxl.

LIMITS (be honest with clients):
- Works on PDFs that contain real text. SCANNED/image-only pages have no text layer;
  the tool lists them as "needs OCR" instead of guessing. Run OCR first (e.g. Adobe
  Acrobat, ABBYY) or extend this tool with pytesseract if Tesseract is installed.
- Cells are copied exactly as extracted. ALWAYS check the output against the PDF
  before delivering; merged cells and unusual layouts can split or shift.
"""
import argparse, sys
import pdfplumber
from openpyxl import Workbook


def parse_pages(spec, total):
    if not spec:
        return list(range(1, total + 1))
    pages = set()
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            pages.update(range(int(a), int(b) + 1))
        else:
            pages.add(int(part))
    return sorted(p for p in pages if 1 <= p <= total)


def extract(pdf_path, pages_spec=None):
    """Return (tables, needs_ocr) where tables = [(page, index, rows)]."""
    tables, needs_ocr = [], []
    with pdfplumber.open(pdf_path) as pdf:
        for n in parse_pages(pages_spec, len(pdf.pages)):
            page = pdf.pages[n - 1]
            if not (page.extract_text() or "").strip():
                needs_ocr.append(n)
                continue
            for i, rows in enumerate(page.extract_tables(), 1):
                clean = [[(c or "").strip() for c in r] for r in rows if any((c or "").strip() for c in r)]
                if clean:
                    tables.append((n, i, clean))
    return tables, needs_ocr


def write_xlsx(tables, out_path):
    wb = Workbook()
    wb.remove(wb.active)
    for page, idx, rows in tables:
        ws = wb.create_sheet(f"p{page}_t{idx}"[:31])
        for r in rows:
            ws.append(r)
    if not wb.sheetnames:
        wb.create_sheet("No tables found")
    wb.save(out_path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--pages")
    a = p.parse_args()
    tables, needs_ocr = extract(a.input, a.pages)
    write_xlsx(tables, a.output)
    print(f"tables found: {len(tables)}  rows: {sum(len(t[2]) for t in tables)}  -> {a.output}")
    if needs_ocr:
        print(f"WARNING: pages with no text layer (need OCR, not converted): {needs_ocr}")
    if not tables:
        sys.exit("no tables detected; check the PDF layout")


if __name__ == "__main__":
    main()
