import pdf_tables_to_excel as t
import pytest
from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, PageBreak, Spacer

DATA = [["Item", "Qty", "Price"], ["Bolt M8", "100", "12.50"], ["Nut M8", "250", "7.25"], ["Washer", "500", "1.10"]]


def make_pdf(path, blank_page=False):
    tbl = Table(DATA, colWidths=[150, 100, 100], rowHeights=28)
    tbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("FONTSIZE", (0, 0), (-1, -1), 14)]))
    story = [tbl]
    if blank_page:
        story += [PageBreak(), Spacer(1, 1)]
    SimpleDocTemplate(str(path), pagesize=A4).build(story)


def make_scanned_pdf(src, dst):
    """Rasterise a text PDF into an image-only PDF (simulates a scan)."""
    from pdf2image import convert_from_path
    img = convert_from_path(str(src), dpi=200)[0].convert("L")
    img.save(str(dst), "PDF", resolution=200)


def test_extracts_table_exactly(tmp_path):
    pdf = tmp_path / "a.pdf"; make_pdf(pdf)
    tables, ocr = t.extract(str(pdf))
    assert tables[0][2] == DATA and ocr == []
    out = tmp_path / "o.xlsx"; t.write_xlsx(tables, str(out))
    ws = load_workbook(out).active
    assert [[c.value for c in r] for r in ws.iter_rows()] == DATA


def test_blank_page_flagged_not_guessed(tmp_path):
    pdf = tmp_path / "b.pdf"; make_pdf(pdf, blank_page=True)
    tables, ocr = t.extract(str(pdf))
    assert len(tables) == 1 and ocr == [2]


def test_scanned_page_without_ocr_is_flagged(tmp_path):
    pytest.importorskip("pdf2image")
    src, scan = tmp_path / "s.pdf", tmp_path / "scan.pdf"
    make_pdf(src); make_scanned_pdf(src, scan)
    tables, needs = t.extract(str(scan))
    assert tables == [] and needs == [1]


def test_scanned_page_with_ocr_reads_table(tmp_path):
    pytest.importorskip("pytesseract"); pytest.importorskip("pdf2image")
    src, scan = tmp_path / "s.pdf", tmp_path / "scan.pdf"
    make_pdf(src); make_scanned_pdf(src, scan)
    tables, needs = t.extract(str(scan), ocr=True)
    assert needs == [] and tables[0][3] is True
    got = tables[0][2]
    # OCR is a best guess: require the same shape and header, and at most one wrong cell.
    assert [len(r) for r in got] == [len(r) for r in DATA] and got[0] == DATA[0]
    wrong = sum(g != e for gr, er in zip(got, DATA) for g, e in zip(gr, er))
    assert wrong <= 1
