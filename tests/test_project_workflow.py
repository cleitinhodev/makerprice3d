import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QFileDialog
from makerprice.classic_ui import MainWindow
from makerprice.classic import read_quote


class ProjectWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.window = MainWindow(self.folder)
        self.addCleanup(self.close_window)
        self.quote = read_quote(Path(__file__).parent / 'fixtures/original_quote.json')
        self.quote.notes = 'Pintura; duas camadas\nAcabamento "fosco"'
        self.window.load_quote(self.quote)

    def close_window(self):
        self.window.dirty = False
        self.window.close()

    def test_project_formats_round_trip(self):
        for extension, export in [('csv', self.window.export_project_csv), ('json', self.window.export_json)]:
            path = str(self.folder / f'miniatura.{extension}')
            with patch.object(QFileDialog, 'getSaveFileName', return_value=(path, '')):
                self.assertTrue(export())
            self.window.new()
            self.assertTrue(self.window.import_path(path))
            self.assertEqual(self.window.current(), self.quote)
            self.assertFalse(self.window.dirty)

    def test_cancel_and_summary_import_preserve_edits(self):
        self.window.client.setText('Cleiton')
        with patch.object(QFileDialog, 'getSaveFileName', return_value=('', '')):
            self.assertFalse(self.window.export_json())
        path = self.folder / 'custos.csv'
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
            self.window.export_csv()
        with self.assertRaises(ValueError):
            self.window.import_path(path)
        self.assertTrue(self.window.dirty)
        self.assertEqual(self.window.client.text(), 'Cleiton')

    def test_layout_keeps_labor_and_slider_visible(self):
        w = self.window
        w.show()
        for width, height in [(1440,800),(1366,768),(1120,680)]:
            w.resize(width,height)
            w.fields['material.custo_fixo'].setText('9999999999')
            self.app.processEvents()
            labor, total = w.panels['Mão de obra'], w.panels['Total']
            self.assertLess(labor.mapTo(w, QPoint(0,labor.height())).y(),total.mapTo(w,QPoint()).y())
            for widget in [labor, total, w.fields['mao_de_obra.horas_trabalhadas'], w.slider, w.price_label]:
                self.assertEqual(widget.visibleRegion().boundingRect(),widget.rect())
            self.assertEqual(w.price_label.text(),'R$ 9.999.999.999,00')

    def test_retarget_graph_from_displayed_proportions(self):
        bar = self.window.bar
        bar.set_values([0,1] + [0]*8)
        bar.animation.setCurrentTime(100)
        mid = bar.values.copy()
        bar.set_values([1,0] + [0]*8)
        self.assertEqual(bar.start,mid)
        bar.animation.setCurrentTime(bar.animation.duration())
        self.assertEqual(bar.values,[1,0] + [0]*8)
        bar.set_animated(False)
        bar.set_values([])
        self.assertEqual(sum(bar.values),0)
