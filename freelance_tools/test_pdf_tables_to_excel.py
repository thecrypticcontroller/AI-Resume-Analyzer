import pdf_tables_to_excel as t
from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, PageBreak, Spacer

DATA = [["Item", "Qty", "Price"], ["Bolt M8", "100", "12.50"], ["Nut M8", "250", "7.25"]]

def make_pdf(path, blank_page=False):
    tbl = Table(DATA)
    tbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black)]))
    story = [tbl]
    if blank_page:
        story += [PageBreak(), Spacer(1, 1)]
    SimpleDocTemplate(str(path), pagesize=A4).build(story)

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
