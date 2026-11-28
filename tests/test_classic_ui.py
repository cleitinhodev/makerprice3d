import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QMessageBox
from makerprice.classic import read_quote, FIELDS, get, expense_row
from makerprice.classic_ui import MainWindow
from makerprice.classic_tools import EnergyDialog

class ClassicUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.window = MainWindow(self.folder.name)
    def tearDown(self):
        self.window.dirty = False
        self.window.close()
        self.folder.cleanup()
    def test_legacy_fields_and_live_recalculation(self):
        q = read_quote(Path(__file__).parent/'fixtures/original_quote.json')
        self.window.load_quote(q)
        for path, _, _ in FIELDS:
            self.assertEqual(self.window.fields[path].text(),get(q.data,path))
        self.assertEqual(self.window.current().data,q.data)
        self.window.fields['material.custo_fixo'].setText('100')
        self.window.markup.setValue(50)
        self.assertEqual(self.window.slider.value(),50)
        self.assertAlmostEqual(self.window.result.price,self.window.result.cost*1.5)
        self.assertTrue(self.window.save())
        self.assertEqual(self.window.library.get(self.window.identity).data,self.window.current().data)
    def test_invalid_import_preserves_work_and_cancel_new(self):
        self.window.fields['material.resina'].setText('123')
        before=self.window.current()
        path=Path(self.folder.name)/'bad.json';path.write_text('{}')
        with self.assertRaises(ValueError):self.window.import_path(path)
        self.assertEqual(self.window.current(),before)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Cancel):self.window.new()
        self.assertEqual(self.window.current(),before)
    def test_expenses_energy_and_invalid_input(self):
        self.window.set_expense(expense_row('Luvas','EPI','2','3'))
        self.assertEqual(self.window.result.categories['Despesas'],6)
        d=EnergyDialog(self.window)
        for edit,value in zip(d.edits,['200','120','30','0,95']):edit.setText(value)
        d.apply()
        self.assertEqual(self.window.fields['energia.impressao'].text(),'0,38')
        self.assertEqual(self.window.result.categories['Energia'],.38)
        self.window.fields['material.resina'].setText('nan')
        self.assertIsNone(self.window.result)
        self.assertEqual(self.window.price_label.text(),'—')
