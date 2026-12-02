import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PySide6.QtCore import QBuffer, QIODevice, QSize
from PySide6.QtGui import QColor, QPalette
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import QApplication

from makerprice.classic import ClassicQuote, FIELDS, calculate, expense_row, read_quote
from makerprice.i18n import use_language
from makerprice.project_pdf import order_html, write_project_pdf


class ProjectPdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        use_language('pt')

    def test_report_matches_fields_and_totals(self):
        quote = read_quote(Path(__file__).parent / 'fixtures/original_quote.json')
        quote.client = '<Cliente & Cia>'
        report = order_html(quote, calculate(quote), date(2026, 12, 1))
        for _, label, _ in FIELDS:
            self.assertIn(label, report)
        for item in ('R$ 73,30', 'R$ 21,99', 'R$ 95,30', 'R$ 7,50', '&lt;Cliente &amp; Cia&gt;'):
            self.assertIn(item, report)
        self.assertLess(report.index('Observações e condições'), report.index('Memória de cálculo'))

    def test_empty_fields_and_explicit_zero(self):
        quote = ClassicQuote()
        quote.data['material']['peso'] = '0'
        report = order_html(quote, calculate(quote), date.today())
        self.assertIn('Peso da peça (g)', report)
        self.assertNotIn('Resina 1 kg (R$)', report)
        self.assertIn('Não informado', report)

    def test_two_page_order_renders_identically_with_light_and_dark_text_palettes(self):
        quote = read_quote(Path(__file__).parent / 'fixtures/original_quote.json')
        quote.notes = 'Projeto de teste.\n' + 'Conferir os detalhes da produção e entrega. ' * 5
        original_palette = self.app.palette()
        self.addCleanup(self.app.setPalette, original_palette)
        with TemporaryDirectory() as folder:
            previews = []
            for ink, paper in [('black', 'white'), ('white', '#161616')]:
                palette = QPalette(original_palette)
                for role in (QPalette.Text, QPalette.WindowText):
                    palette.setColor(role, QColor(ink))
                for role in (QPalette.Base, QPalette.Window):
                    palette.setColor(role, QColor(paper))
                self.app.setPalette(palette)
                path = Path(folder) / 'ordem.pdf'
                write_project_pdf(path, quote)
                buffer = QBuffer()
                buffer.setData(path.read_bytes())
                buffer.open(QIODevice.ReadOnly)
                pdf = QPdfDocument()
                pdf.load(buffer)
                self.assertEqual(pdf.pageCount(), 2)
                pages = [pdf.render(i, QSize(595, 842)) for i in range(pdf.pageCount())]
                self.assertTrue(all(not page.isNull() for page in pages))
                previews.append(pages)
                pdf.close()
            self.assertEqual(previews[0], previews[1])

    def test_export_replaces_previous_pdf_with_paged_order(self):
        quote = ClassicQuote()
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'ordem.pdf'
            write_project_pdf(path, quote)
            quote.data['despesas']['tabela'] = [expense_row(f'Item {i}', 'EPI', 2, 5) for i in range(170)]
            write_project_pdf(path, quote)
            buffer = QBuffer()
            buffer.setData(path.read_bytes())
        buffer.open(QIODevice.ReadOnly)
        pdf = QPdfDocument()
        pdf.load(buffer)
        self.assertEqual(pdf.error(), QPdfDocument.Error.None_)
        self.assertGreater(pdf.pageCount(), 2)
        text = ' '.join(pdf.getAllText(page).text() for page in range(pdf.pageCount()))
        self.assertIn('Item 169', text)
        self.assertIn('Memória de cálculo', text)
        pdf.close()
