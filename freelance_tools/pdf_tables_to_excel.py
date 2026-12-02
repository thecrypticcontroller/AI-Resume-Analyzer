#!/usr/bin/env python3
"""Extract tables from a PDF into an Excel workbook (one sheet per table).

  python pdf_tables_to_excel.py input.pdf output.xlsx [--pages 1-3,5] [--ocr] [--dpi 200]

Requires: pdfplumber, openpyxl. For scanned pages (--ocr) also: pytesseract, pdf2image and
the tesseract + poppler programs (apt install tesseract-ocr poppler-utils).

LIMITS (be honest with clients):
- Pages with a real text layer are extracted exactly. Image-only pages are listed as
  "needs OCR" unless you pass --ocr.
- OCR output is a BEST GUESS: digits can be misread (0/O, 1/l, 5/S) and rows/columns are
  rebuilt from word positions. OCR sheets are named "...ocr" and must be checked by a
  person against the PDF, cell by cell, before delivery.
"""
import argparse, sys
from statistics import median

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


def ocr_page_rows(pdf_path, page_no, gap_factor=2.0, dpi=200):
    """OCR one page and rebuild rows/cells from word positions. Returns a list of rows."""
    import pytesseract
    from pdf2image import convert_from_path

    img = convert_from_path(pdf_path, dpi=dpi, first_page=page_no, last_page=page_no)[0]
    lines = {}
    for psm in (4, 3, 6):  # layout modes; 6 fails on mostly-blank pages, so try others first
        d = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config=f"--psm {psm}")
        for i, txt in enumerate(d["text"]):
            if txt.strip() and float(d["conf"][i]) >= 0:
                key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
                lines.setdefault(key, []).append((d["left"][i], d["width"][i], d["height"][i], d["top"][i], txt.strip()))
        if lines:
            break
    if not lines:
        return []
    gap = gap_factor * median(w[2] for ws in lines.values() for w in ws)
    rows = []
    for words in sorted(lines.values(), key=lambda ws: median(w[3] for w in ws)):
        words.sort()
        cells, cur, last_end = [], [words[0][4]], words[0][0] + words[0][1]
        for left, width, _, _, txt in words[1:]:
            if left - last_end > gap:
                cells.append(" ".join(cur))
                cur = [txt]
            else:
                cur.append(txt)
            last_end = left + width
        cells.append(" ".join(cur))
        rows.append(cells)
    return rows


def extract(pdf_path, pages_spec=None, ocr=False, dpi=200):
    """Return (tables, needs_ocr). tables = [(page, index, rows, is_ocr)]."""
    tables, needs_ocr = [], []
    with pdfplumber.open(pdf_path) as pdf:
        for n in parse_pages(pages_spec, len(pdf.pages)):
            page = pdf.pages[n - 1]
            if not (page.extract_text() or "").strip():
                if ocr:
                    rows = ocr_page_rows(pdf_path, n, dpi=dpi)
                    if rows:
                        tables.append((n, 1, rows, True))
                        continue
                needs_ocr.append(n)
                continue
            for i, rows in enumerate(page.extract_tables(), 1):
                clean = [[(c or "").strip() for c in r] for r in rows if any((c or "").strip() for c in r)]
                if clean:
                    tables.append((n, i, clean, False))
    return tables, needs_ocr


def write_xlsx(tables, out_path):
    wb = Workbook()
    wb.remove(wb.active)
    for page, idx, rows, is_ocr in tables:
        ws = wb.create_sheet(f"p{page}_t{idx}{'_ocr' if is_ocr else ''}"[:31])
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
    p.add_argument("--dpi", type=int, default=200, help="OCR render resolution; match the scan's dpi (try 150-300)")
    p.add_argument("--ocr", action="store_true", help="OCR image-only pages (best guess, verify by hand)")
    a = p.parse_args()
    tables, needs_ocr = extract(a.input, a.pages, a.ocr, a.dpi)
    write_xlsx(tables, a.output)
    print(f"tables found: {len(tables)}  rows: {sum(len(t[2]) for t in tables)}  -> {a.output}")
    if any(t[3] for t in tables):
        print("NOTE: sheets ending in _ocr were read by OCR. Verify every cell against the PDF before delivering.")
    if needs_ocr:
        print(f"WARNING: pages not converted (no text layer; use --ocr or OCR first): {needs_ocr}")
    if not tables:
        sys.exit("no tables detected; check the PDF layout")


if __name__ == "__main__":
    main()
