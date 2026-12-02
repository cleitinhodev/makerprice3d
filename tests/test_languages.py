import json
import os
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication
from makerprice.classic import FIELDS, read_quote
from makerprice.classic_ui import MainWindow
from makerprice.guide import FIELD_TIPS, SECTIONS
from makerprice.i18n import LANGUAGES, resolve_language, tr
from makerprice.project_csv import write_project_csv, read_project_csv


class LanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_system_and_manual_language(self):
        self.assertEqual(resolve_language('system', 'pt-BR'), 'pt')
        self.assertEqual(resolve_language('system', 'de_CH'), 'de')
        self.assertEqual(resolve_language('system', 'zh-Hans-CN'), 'zh')
        self.assertEqual(resolve_language('system', 'pl-PL'), 'en')
        self.assertEqual(resolve_language('ja', 'en-US'), 'ja')

    def test_catalog_coverage_and_variables(self):
        directory = Path(__file__).resolve().parents[1] / 'makerprice' / 'locales'
        keys = set(json.loads((directory / 'en.json').read_text(encoding='utf-8')))
        expected = set(FIELD_TIPS.values()) | {title for _, title, _ in FIELDS}
        for title, _, formula, explanation in SECTIONS:
            expected.update(filter(None, (title, formula, explanation)))
        self.assertFalse(expected - keys)
        def variables(template):
            return {field for _, field, _, _ in Formatter().parse(template) if field}
        for code in LANGUAGES.keys() - {'pt'}:
            catalog = json.loads((directory / f'{code}.json').read_text(encoding='utf-8'))
            self.assertEqual(set(catalog), keys)
            for src, dest in catalog.items():
                self.assertTrue(dest.strip())
                self.assertEqual(variables(src), variables(dest), (code, src))

    def test_switch_preserves_project_and_exports(self):
        with TemporaryDirectory() as folder:
            window = MainWindow(folder)
            try:
                quote = read_quote(Path(__file__).parent / 'fixtures/original_quote.json')
                quote.title = 'Despesas'
                quote.notes = 'Texto original: <A> & B'
                window.load_quote(quote, filename='meu.json')
                window.client.setText('Material')
                original = window.current()
                price = window.result.price
                window.show_help()
                window.help_dialog.topics.setCurrentRow(2)
                for code in LANGUAGES:
                    with self.subTest(code=code):
                        window.language_picker.activated.emit(window.language_picker.findData(code))
                        self.assertEqual(window.language, code)
                        self.assertEqual(window.current(), original)
                        self.assertEqual(window.result.price, price)
                        self.assertTrue(window.dirty)
                        self.assertEqual(window.help_dialog.topics.currentRow(), 2)
                        self.assertIn(tr('Preço LCD (R$)'), window.help_dialog.article.toPlainText())
                        self.assertEqual(window.fields['material.resina'].toolTip(), tr(FIELD_TIPS['material.resina']))
                        window.write_pdf(Path(folder) / f'{code}.pdf')
                        path = Path(folder) / 'orcamento.csv'
                        write_project_csv(path, window.current())
                        self.assertEqual(read_project_csv(path), original)
                window.fields['material.resina'].setText('nan')
                window.change_language('fr')
                self.assertIsNone(window.result)
                self.assertEqual(window.fields['material.resina'].text(), 'nan')
            finally:
                window.dirty = False
                window.close()
            reopened = MainWindow(folder)
            try:
                self.assertEqual(reopened.language, 'fr')
                reopened.change_language('system')
                self.assertEqual(reopened.settings.value('language'), 'system')
            finally:
                reopened.close()
