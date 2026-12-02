"""Qt port of the original eight-panel calculator and its individual fields."""
import csv
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path

from PySide6.QtCore import Qt, QStandardPaths, QUrl
from PySide6.QtGui import QAction, QKeySequence, QPainter, QColor, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout,
 QHBoxLayout, QGridLayout, QLineEdit, QSlider, QSpinBox, QScrollArea, QDialog,
 QDialogButtonBox, QFormLayout, QTableWidget, QTableWidgetItem, QHeaderView,
 QAbstractItemView, QComboBox, QTextEdit, QFileDialog, QMessageBox, QInputDialog, QMenu, QSizePolicy)
from .classic import (ClassicQuote, FIELDS, CATEGORY_COLORS, get, put, calculate,
                      read_quote, expense_row, expense_value, convert, energy_usage, money)
from .storage import Library, write_document
from .project_pdf import write_project_pdf
from .i18n import tr
from .language_menu import activate, language_picker
from .guide import FIELD_TIPS
from .info import AboutDialog, HelpDialog
from .theme import label, button, DASH_STYLE
from .display import PriceDisplay, NeonPanel
from .project_csv import read_project_csv, write_project_csv
from PySide6.QtCore import QSettings, QVariantAnimation, QEasingCurve
from PySide6.QtGui import QFontDatabase


class OriginalBar(QWidget):
    def __init__(self):
        super().__init__()
        self.values = [0.] * len(CATEGORY_COLORS)
        self.target = self.values.copy()
        self.start = self.values.copy()
        self.animated = True
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(320)
        self.animation.setStartValue(0.)
        self.animation.setEndValue(1.)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.valueChanged.connect(self.advance)
        self.setFixedHeight(15)

    def set_animated(self, enabled):
        self.animated = enabled
        if not enabled:
            self.animation.stop()
            self.advance(1.)

    def set_values(self, amounts):
        total = sum(amounts)
        target = [v / total for v in amounts] if total else [0.] * len(CATEGORY_COLORS)
        if target == self.target:
            return
        self.animation.stop()
        self.start = self.values.copy()
        self.target = target
        if self.animated:
            self.animation.start()
        else:
            self.advance(1.)

    def advance(self, fraction):
        self.values = [a + (b - a) * fraction for a, b in zip(self.start, self.target)] if fraction < 1 else self.target.copy()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        total = sum(self.values)
        painter.fillRect(self.rect(), QColor('#293548'))
        if total <= 0:
            return
        x = 0
        for value, color in zip(self.values, CATEGORY_COLORS.values()):
            end = x + value * self.width()
            painter.fillRect(round(x), 0, round(end) - round(x), self.height(), QColor(color))
            x = end


class MainWindow(QMainWindow):
    def __init__(self, data_dir=None):
        super().__init__()
        self.data_dir = Path(data_dir or QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
        self.library = Library(self.data_dir / 'original-qt.sqlite3', loader=ClassicQuote.from_document)
        self.loading = True
        self.dirty = False
        self.identity = None
        self.notes = ''
        self.expenses = []
        self.settings = QSettings(str(self.data_dir / 'preferencias.ini'), QSettings.IniFormat)
        self.filename = ''
        self.result = None
        self.setStyleSheet(DASH_STYLE + '''
QLineEdit { min-height: 20px; padding: 3px 6px; }
QLabel#price { font-size: 40px; }
QSlider::groove:horizontal { height: 6px; background: #384457; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #ff4c9d; border-radius: 3px; }
QSlider::handle:horizontal { background: qlineargradient(x1:0, y1:1, x2:1, y2:0, stop:0 #b91860, stop:0.5 #f12a88, stop:1 #ff98c8); width: 16px; margin: -5px 0; border-radius: 8px; }
QMenu { background: #1d2939; padding: 6px; }
QMenu::item { padding: 8px 16px; }
QMenu::item:selected { background: #324b60; }
''')
        self.setMinimumSize(1120, 680)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1440, max(1120, screen.width()-40)), min(800, max(680, screen.height()-50)))
        self.preference = self.settings.value('language', 'system')
        self.language = activate(self.preference)
        for shortcut, fn in [('F1', self.show_help), ('Ctrl+S', self.export_json), ('Ctrl+N', self.new), ('Ctrl+O', self.open_file), ('Ctrl+Shift+S', self.export_json)]:
            action = QAction(self)
            action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(fn)
            self.addAction(action)
        self.build_dashboard()
        self.load_quote(ClassicQuote(title=tr('Sem título')), automatic_title=True)

    def build_dashboard(self):
        self.fields = {}
        self.subtotals = {}
        self.panels = {}
        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 10, 12, 8)
        outer.setSpacing(8)
        toolbar = QHBoxLayout()
        brand = label('Maker Price 3D', 'heading')
        if 'Agency FB' in QFontDatabase.families():
            brand.setStyleSheet("font-family: 'Agency FB'; font-size: 22px; font-weight: bold")
        toolbar.addWidget(brand)
        self.file_caption = label('Sem título', 'muted')
        self.file_caption.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        toolbar.addWidget(self.file_caption, 1)
        for title, fn in [('Novo', self.new), ('Importar', self.open_file), ('Biblioteca', self.show_library),
                          ('Perfis', self.show_profiles)]:
            toolbar.addWidget(button(title, fn))
        export = button('Exportar ▾', lambda: None, True)
        menu = QMenu(export)
        for title, fn in [('Projeto editável (JSON)', self.export_json), ('Projeto editável (CSV)', self.export_project_csv), ('Resumo de custos (CSV)', self.export_csv), ('Ordem de projeto (PDF)', self.export_pdf)]:
            menu.addAction(tr(title), fn)
        export.setMenu(menu)
        toolbar.addWidget(export)
        tools = button('Ferramentas ▾', lambda: None)
        menu = QMenu(tools)
        for title, fn in [('Consumo de energia', self.show_energy), ('Conversor de moedas', self.show_currency),
                          ('Observações da proposta', self.edit_notes),
                          ('Ajuda', self.show_help)]:
            menu.addAction(tr(title), fn)
        preferences = menu.addMenu(tr('Configurações'))
        for key, title in [('roleta', 'Animar dígitos do total'), ('grafico', 'Animar gráfico de custos'), ('neon', 'Brilho neon das bordas')]:
            action = preferences.addAction(tr(title))
            action.setCheckable(True)
            action.setChecked(self.settings.value(key, True, type=bool))
            action.toggled.connect(lambda enabled, k=key: self.set_effect(k, enabled))
        tools.setMenu(menu)
        toolbar.addWidget(tools)
        about = button('♥', self.show_about)
        about.setToolTip(tr('Sobre o Maker Price 3D'))
        about.setAccessibleName(tr('Sobre o Maker Price 3D'))
        about.setCursor(Qt.PointingHandCursor)
        about.setStyleSheet("QPushButton {color:#ff85b7; font-size:17px; padding:3px 9px;} QPushButton:hover {background:#543047;}")
        toolbar.addWidget(about)
        self.language_picker = language_picker(self.preference, self.change_language)
        toolbar.addWidget(self.language_picker)
        self.help_dialog = None
        self.about_dialog = None
        outer.addLayout(toolbar)
        identity = QHBoxLayout()
        self.project_name = QLineEdit()
        self.project_name.textChanged.connect(self.title_edited)
        self.client = QLineEdit()
        for title, widget in [('Projeto', self.project_name), ('Cliente', self.client)]:
            widget.setMaxLength(300)
            widget.textChanged.connect(self.changed)
            identity.addWidget(label(title, 'muted'))
            identity.addWidget(widget, 1)
        outer.addLayout(identity)
        content = QHBoxLayout()
        content.setSpacing(10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        costs = QWidget()
        cost_layout = QHBoxLayout(costs)
        cost_layout.setContentsMargins(0, 0, 4, 0)
        cost_layout.setSpacing(10)
        first, second = QVBoxLayout(), QVBoxLayout()
        first.setSpacing(9)
        second.setSpacing(9)
        cost_layout.addLayout(first, 1)
        cost_layout.addLayout(second, 1)
        scroll.setWidget(costs)
        content.addWidget(scroll, 2)
        right = QVBoxLayout()
        right.setSpacing(9)
        content.addLayout(right, 1)
        box = self.panel(first, 'Material')
        self.field_grid(box, 'material', columns=2)
        box = self.panel(first, 'Energia', 'Gasto em energia')
        self.field_grid(box, 'energia', columns=2)
        box.addWidget(button('Calculadora de consumo kWh', self.show_energy))
        box = self.panel(first, 'Desgaste')
        box.addWidget(label('LCD', 'muted'))
        self.field_grid(box, paths=[x[0] for x in FIELDS[8:11]], columns=3)
        box.addWidget(label('FEP', 'muted'))
        self.field_grid(box, paths=[x[0] for x in FIELDS[11:14]], columns=3)
        self.field_grid(box, paths=['desgaste.manutencao_fixa_extra'], columns=1)
        first.setStretch(2, 1)
        self.build_finishing(second)
        self.build_expenses(second)
        second.setStretch(1, 1)
        box = self.panel(right, 'Logística')
        self.field_grid(box, 'logistica', columns=2)
        box = self.panel(right, 'Mão de obra')
        self.field_grid(box, 'mao_de_obra', columns=2)
        self.build_total(right)
        right.setStretch(2, 1)
        outer.addLayout(content, 1)
        self.build_library()
        self.statusBar().showMessage(tr('Ctrl+S exporta o projeto · Ctrl+O importa JSON ou CSV'))

    def change_language(self, preference):
        if preference == self.preference:
            return
        quote = self.current()
        dirty = self.dirty
        topic = self.help_dialog.topics.currentRow() if self.help_dialog and self.help_dialog.isVisible() else None
        about_visible = self.about_dialog and self.about_dialog.isVisible()
        library_visible = self.library_dialog.isVisible()
        search = self.search.text()
        for dialog in (self.library_dialog, self.help_dialog, self.about_dialog):
            if dialog:
                dialog.close()
                dialog.deleteLater()
        self.preference = preference
        self.language = activate(preference)
        self.settings.setValue('language', preference)
        self.loading = True
        self.build_dashboard()
        if self.automatic_title and self.identity is None and not self.filename:
            quote.title = tr('Sem título')
        self.display_quote(quote, self.identity, self.filename)
        self.dirty = dirty
        self.update_title()
        self.search.setText(search)
        if library_visible:
            self.show_library()
        if topic is not None:
            self.show_help()
            self.help_dialog.topics.setCurrentRow(topic)
        if about_visible:
            self.show_about()

    def panel(self, parent, name, title=None, color=None, subtotal=True):
        color = color or CATEGORY_COLORS.get(name, '#ff4c9d')
        frame = NeonPanel(color)
        frame.glow = self.settings.value('neon', True, type=bool)
        frame.setObjectName('originalStage' + str(len(self.panels)))
        frame.setStyleSheet(f'QFrame#{frame.objectName()} {{ background: #171f2b; border: 1px solid {color}; border-top: 3px solid {color}; border-radius: 9px; }}')
        box = QVBoxLayout(frame)
        box.setContentsMargins(11, 9, 11, 10)
        box.setSpacing(6)
        head = QHBoxLayout()
        title_label = label(title or name, 'heading')
        title_label.setStyleSheet(f'color: {color}; font-weight: 700;')
        head.addWidget(title_label)
        head.addStretch()
        if subtotal:
            value = label('R$ 0,00')
            value.setStyleSheet(f'color: {color}; font-weight: 700;')
            head.addWidget(value)
            self.subtotals[name] = value
        box.addLayout(head)
        parent.addWidget(frame)
        self.panels[name] = frame
        return box

    def field_grid(self, box, group=None, paths=None, columns=2):
        selected = [f for f in FIELDS if (paths is not None and f[0] in paths) or (paths is None and f[0].startswith(group+'.'))]
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        for i, (path, title, kind) in enumerate(selected):
            row, col = (i // columns) * 2, i % columns
            caption = label(title, 'muted', True)
            caption.setStyleSheet('font-size: 11px;')
            edit = QLineEdit()
            edit.setMaxLength(40)
            edit.setMinimumWidth(45)
            edit.setPlaceholderText('—')
            edit.setAlignment(Qt.AlignRight)
            tip = tr(FIELD_TIPS[path])
            edit.setToolTip(tip)
            caption.setToolTip(tip)
            edit.textChanged.connect(self.changed)
            self.fields[path] = edit
            grid.addWidget(caption, row, col)
            grid.addWidget(edit, row+1, col)
        for col in range(columns):
            grid.setColumnStretch(col, 1)
        box.addLayout(grid)

    def build_finishing(self, parent):
        box = self.panel(parent, 'Acabamento', color='#c6d0e4', subtotal=False)
        row = QHBoxLayout()
        row.setSpacing(7)
        for key, title in [('lavagem', 'Lavagem'), ('lixa', 'Lixa'), ('pintura', 'Pintura')]:
            column = QVBoxLayout()
            title_label = label(title, 'heading')
            title_label.setStyleSheet(f'color: {CATEGORY_COLORS[title]}; font-weight: 700;')
            column.addWidget(title_label)
            self.field_grid(column, 'acabamento.' + key, columns=1)
            total = label('R$ 0,00')
            total.setStyleSheet(f'background: {CATEGORY_COLORS[title]}; color: #111821; padding: 7px; border-radius: 5px; font-weight: 700;')
            column.addWidget(total)
            self.subtotals[title] = total
            row.addLayout(column, 1)
        box.addLayout(row)

    def build_expenses(self, parent):
        box = self.panel(parent, 'Despesas')
        self.expense_table = QTableWidget(0, 4)
        self.expense_table.setHorizontalHeaderLabels([tr(item) for item in ['Nome', 'Tipo', 'Qtd', 'Valor']])
        self.configure_table(self.expense_table)
        self.expense_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.expense_table.setMinimumHeight(145)
        self.expense_table.doubleClicked.connect(lambda: self.edit_expense(True))
        box.addWidget(self.expense_table, 1)
        row = QHBoxLayout()
        for title, fn in [('Adicionar', lambda: self.edit_expense(False)), ('Editar', lambda: self.edit_expense(True)),
                          ('Excluir', self.delete_expense), ('Limpar', self.clear_expenses)]:
            row.addWidget(button(title, fn))
        box.addLayout(row)
        box.addWidget(label('Valor da linha = quantidade × valor unitário.', 'muted', True))

    def build_total(self, parent):
        box = self.panel(parent, 'Total', color='#ff4c9d', subtotal=False)
        row = QHBoxLayout()
        row.addWidget(label('Lucro estimado', 'heading'))
        row.addStretch()
        self.markup = QSpinBox()
        self.markup.setRange(0, 100)
        self.markup.setSuffix(' %')
        self.markup.valueChanged.connect(self.change_markup)
        row.addWidget(self.markup)
        box.addLayout(row)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.valueChanged.connect(self.markup.setValue)
        box.addWidget(self.slider)
        self.bar = OriginalBar()
        self.bar.set_animated(self.settings.value('grafico', True, type=bool))
        box.addWidget(self.bar)
        legend = QGridLayout()
        legend.setSpacing(2)
        for i, (name, color) in enumerate(CATEGORY_COLORS.items()):
            item = label('● ' + tr('Trabalho' if name == 'Mão de obra' else name))
            item.setStyleSheet(f'color: {color}; font-size: 10px;')
            legend.addWidget(item, i//5, i%5)
        box.addLayout(legend)
        grid = QGridLayout()
        self.total_cost, self.total_profit, self.suggestion = label(''), label(''), label('')
        for col, (title, widget) in enumerate([('Total gasto', self.total_cost), ('Lucro', self.total_profit), ('Sugestão', self.suggestion)]):
            grid.addWidget(label(title, 'muted'), 0, col)
            widget.setStyleSheet('font-size: 17px; font-weight: 700;')
            grid.addWidget(widget, 1, col)
        box.addLayout(grid)
        self.price_label = PriceDisplay()
        self.price_label.set_animated(self.settings.value('roleta', True, type=bool))
        box.addWidget(self.price_label, 1)
        self.warning = label('', 'muted', True)
        self.warning.setStyleSheet('font-size: 10px; color: #d8b179;')
        box.addWidget(self.warning)
        self.slider.setToolTip(tr('Percentual de lucro aplicado sobre o custo.'))
        box.addWidget(button('Exportar ordem de projeto PDF', self.export_pdf, True))

    @staticmethod
    def configure_table(table):
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().hide()
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setShowGrid(False)

    def current(self):
        q = ClassicQuote(title=self.project_name.text(), client=self.client.text(), notes=self.notes)
        for path, edit in self.fields.items():
            put(q.data, path, edit.text())
        q.data['despesas']['tabela'] = deepcopy(self.expenses)
        q.data['lucro']['estado'] = self.markup.value()
        return q

    def load_quote(self, quote, identity=None, filename='', automatic_title=False):
        quote.validate()
        calculate(quote)
        self.automatic_title = automatic_title
        self.display_quote(quote, identity, filename)

    def display_quote(self, quote, identity, filename):
        self.loading = True
        self.filename = filename
        self.project_name.setText(quote.title)
        self.client.setText(quote.client)
        self.notes = quote.notes
        for path, widget in self.fields.items():
            widget.setText(get(quote.data, path))
        self.expenses = deepcopy(quote.data['despesas']['tabela'])
        self.refresh_expenses()
        self.markup.setValue(quote.data['lucro']['estado'])
        self.slider.setValue(self.markup.value())
        self.identity = identity
        self.loading = False
        self.dirty = False
        self.update_title()
        self.recalculate()

    def change_markup(self, value):
        self.slider.setValue(value)
        self.changed()

    def changed(self, *args):
        if self.loading:
            return
        self.dirty = True
        self.update_title()
        self.recalculate()

    def title_edited(self):
        if not self.loading:
            self.automatic_title = False

    def update_title(self):
        caption = self.filename or self.project_name.text().strip() or tr('Sem título')
        self.file_caption.setText(caption)
        self.file_caption.setToolTip(caption)
        self.setWindowTitle(('● ' if self.dirty else '') + 'Maker Price 3D — ' + (self.project_name.text() or tr('Sem título')))

    def recalculate(self):
        try:
            self.result = calculate(self.current())
        except (ValueError, TypeError, OverflowError) as exc:
            self.result = None
            self.price_label.setText('—')
            for widget in [*self.subtotals.values(), self.total_cost, self.total_profit, self.suggestion]:
                widget.setText('—')
            self.warning.setText(str(exc))
            self.warning.show()
            self.bar.set_values([])
            return
        r = self.result
        for category, value in r.categories.items():
            self.subtotals[category].setText(money(value))
        self.total_cost.setText(money(r.cost))
        self.total_profit.setText(money(r.profit))
        self.suggestion.setText(tr(r.suggestion))
        self.suggestion.setStyleSheet(f'font-size: 15px; font-weight: 700; color: {r.suggestion_color};')
        self.price_label.setText(money(r.price))
        self.bar.set_values([max(0, value) for value in r.categories.values()] + [r.profit])
        self.warning.setText(tr('Limite de R$ 9.999.999.999,00 atingido.') if r.capped else '')
        self.warning.setVisible(r.capped)

    def refresh_expenses(self):
        self.expense_table.setRowCount(len(self.expenses))
        for row, values in enumerate(self.expenses):
            for col, text in enumerate(values):
                self.expense_table.setItem(row, col, QTableWidgetItem(str(text)))

    def set_expense(self, values, index=None):
        probe = self.current()
        if index is None:
            probe.data['despesas']['tabela'].append(values)
        else:
            probe.data['despesas']['tabela'][index] = values
        probe.validate()
        self.expenses = probe.data['despesas']['tabela']
        self.refresh_expenses()
        self.changed()

    def edit_expense(self, editing):
        index = self.expense_table.currentRow() if editing else None
        if editing and index < 0:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Editar despesa') if editing else tr('Adicionar despesa'))
        form = QFormLayout(dialog)
        edits = []
        for title in ('Nome', 'Tipo', 'Quantidade', 'Valor unitário (R$)'):
            edit = QLineEdit()
            edit.setMaxLength(200 if len(edits)<2 else 40)
            form.addRow(tr(title), edit)
            edits.append(edit)
        if editing:
            name, kind, qty, total = self.expenses[index]
            quantity = int(qty)
            values = [name, kind, qty, str(expense_value(self.expenses[index])/quantity if quantity else 0)]
            for widget, value in zip(edits, values): widget.setText(str(value))
        else:
            edits[2].setText('1')
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        form.addRow(buttons)
        def accept():
            try:
                values = expense_row(*(edit.text() for edit in edits))
                self.set_expense(values, index)
                dialog.accept()
            except (ValueError, OverflowError) as exc:
                self.failure(exc)
        buttons.accepted.connect(accept)
        buttons.rejected.connect(dialog.reject)
        dialog.exec()

    def delete_expense(self):
        row = self.expense_table.currentRow()
        if row >= 0:
            del self.expenses[row]
            self.refresh_expenses()
            self.changed()

    def clear_expenses(self):
        if self.expenses and QMessageBox.question(self, tr('Limpar despesas'), tr('Remover todas as despesas deste orçamento?')) == QMessageBox.Yes:
            self.expenses = []
            self.refresh_expenses()
            self.changed()

    def failure(self, exc):
        QMessageBox.warning(self, tr('Não foi possível concluir'), str(exc))

    def save(self):
        try:
            quote = self.current()
            calculate(quote)
            self.identity = self.library.save(quote, self.identity)
            self.dirty = False
            self.update_title()
            self.refresh_history()
            self.statusBar().showMessage(tr('Orçamento salvo na biblioteca.'), 5000)
            return True
        except Exception as exc:
            self.failure(exc)
            return False

    def confirm_replace(self):
        if not self.dirty: return True
        answer = QMessageBox.question(self, tr('Salvar alterações?'), tr('Deseja exportar o projeto em JSON antes de continuar?'),
                                      QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
        return self.export_json() if answer == QMessageBox.Save else answer == QMessageBox.Discard

    def new(self):
        if self.confirm_replace(): self.load_quote(ClassicQuote(title=tr('Sem título')), automatic_title=True)

    def import_path(self, path):
        # Fully parse and calculate before asking to replace or touching any field.
        quote = read_project_csv(path) if Path(path).suffix.lower() == '.csv' else read_quote(path)
        calculate(quote)
        if self.confirm_replace():
            self.load_quote(quote, filename=Path(path).name)
            self.dirty = False
            self.update_title()
            return True
        return False

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('Importar projeto'), '', tr('Projetos (*.json *.csv);;JSON (*.json);;CSV de projeto (*.csv)'), options=QFileDialog.DontUseNativeDialog)
        if path:
            try: self.import_path(path)
            except Exception as exc: self.failure(exc)

    def export_json(self):
        return self.export_project('json', write_document)

    def export_project_csv(self):
        return self.export_project('csv', write_project_csv)

    def export_project(self, extension, writer):
        try:
            quote = self.current()
            calculate(quote)
            name = (Path(self.filename).stem if self.filename else tr('orcamento')) + '.' + extension
            path, _ = QFileDialog.getSaveFileName(self, tr('Exportar projeto'), name, f'{extension.upper()} (*.{extension})', options=QFileDialog.DontUseNativeDialog)
            if not path:
                return False
            writer(path, quote)
            self.filename = Path(path).name
            self.dirty = False
            self.update_title()
            self.statusBar().showMessage(tr('Projeto exportado em {file}').format(file=self.filename), 5000)
            return True
        except Exception as exc:
            self.failure(exc)
            return False

    def build_library(self):
        self.library_dialog = QDialog(self)
        self.library_dialog.setWindowTitle(tr('Biblioteca — cálculos originais'))
        self.library_dialog.resize(800, 500)
        box = QVBoxLayout(self.library_dialog)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('Buscar projeto ou cliente…'))
        self.search.textChanged.connect(self.refresh_history)
        box.addWidget(self.search)
        self.history = QTableWidget(0, 3)
        self.history.setHorizontalHeaderLabels([tr(item) for item in ['Projeto', 'Cliente', 'Atualização']])
        self.configure_table(self.history)
        self.history.doubleClicked.connect(lambda: self.open_history(False))
        box.addWidget(self.history)
        row = QHBoxLayout()
        row.addWidget(button('Abrir', lambda: self.open_history(False), True))
        row.addWidget(button('Duplicar', lambda: self.open_history(True)))
        row.addWidget(button('Guardar projeto atual', self.save))
        box.addLayout(row)

    def refresh_history(self, *args):
        self.history_rows = self.library.list(self.search.text())
        self.history.setRowCount(len(self.history_rows))
        for row, (_, title, client, date) in enumerate(self.history_rows):
            for col, text in enumerate((title, client, datetime.fromisoformat(date).astimezone().strftime('%d/%m/%Y %H:%M'))):
                self.history.setItem(row, col, QTableWidgetItem(text))

    def show_library(self):
        self.refresh_history()
        self.library_dialog.show()
        self.library_dialog.raise_()

    def open_history(self, duplicate=False):
        row = self.history.currentRow()
        if row < 0: return
        try:
            identity = self.history_rows[row][0]
            quote = self.library.get(identity)
            if self.confirm_replace():
                if duplicate: quote.title += tr(' — cópia')
                self.load_quote(quote, None if duplicate else identity)
                self.dirty = duplicate
                self.update_title()
                self.library_dialog.hide()
        except Exception as exc: self.failure(exc)

    def edit_notes(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Observações da proposta'))
        dialog.resize(550, 300)
        box = QVBoxLayout(dialog)
        edit = QTextEdit()
        edit.setPlainText(self.notes)
        box.addWidget(edit)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.addWidget(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() == QDialog.Accepted:
            self.notes = edit.toPlainText()
            self.changed()

    def show_profiles(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Perfis de custos'))
        dialog.resize(480, 200)
        box = QVBoxLayout(dialog)
        group = QComboBox()
        group.addItems([tr(item) for item in ['Material', 'Impressora / desgaste', 'Acabamento']])
        saved = QComboBox()
        box.addWidget(group)
        box.addWidget(saved)
        keys = [('material.resina','material.suporte','material.custo_fixo'),
                tuple(path for path, _, _ in FIELDS if path.startswith('desgaste.') and not path.endswith('tempo_total')),
                tuple(path for path, _, _ in FIELDS if path.startswith('acabamento.'))]
        def refresh():
            saved.clear()
            for name, payload in self.library.profiles('original-'+str(group.currentIndex())):
                saved.addItem(name, payload)
        group.currentIndexChanged.connect(refresh)
        def save_profile():
            name, ok = QInputDialog.getText(dialog, tr('Salvar perfil'), tr('Nome:'))
            if not ok or not name.strip(): return
            kind = 'original-'+str(group.currentIndex())
            if any(n == name.strip() for n, _ in self.library.profiles(kind)):
                if QMessageBox.question(dialog, tr('Substituir perfil'), tr('Já existe um perfil com esse nome. Substituir?')) != QMessageBox.Yes: return
            try:
                self.current().validate()
                payload = {key: self.fields[key].text() for key in keys[group.currentIndex()]}
                self.library.save_profile(kind, name.strip(), payload)
                refresh()
            except Exception as exc: self.failure(exc)
        def apply():
            payload = saved.currentData()
            if not payload: return
            try:
                quote = self.current()
                for key in keys[group.currentIndex()]: put(quote.data, key, payload[key])
                self.load_quote(quote, self.identity, self.filename)
                self.dirty = True
                self.update_title()
                dialog.accept()
            except Exception as exc: self.failure(exc)
        box.addWidget(label('Material preserva o peso da peça; impressora preserva o tempo. Acabamento salva todos os seus campos.', 'muted', True))
        row = QHBoxLayout()
        row.addWidget(button('Salvar campos atuais', save_profile))
        row.addWidget(button('Aplicar perfil', apply, True))
        box.addLayout(row)
        refresh()
        dialog.exec()

    def export_csv(self):
        try:
            r = calculate(self.current())
            path, _ = QFileDialog.getSaveFileName(self, tr('Exportar custos'), tr('custos.csv'), 'CSV (*.csv)', options=QFileDialog.DontUseNativeDialog)
            if path:
                with open(path, 'w', encoding='utf-8-sig', newline='') as stream:
                    writer = csv.writer(stream, delimiter=';')
                    writer.writerow([tr(item) for item in ['Categoria', 'Valor (R$)']])
                    for key, value in [*r.categories.items(), ('Total gasto', r.cost), ('Lucro', r.profit), ('Preço final', r.price)]:
                        writer.writerow([tr(key), f'{value:,.2f}'.translate(str.maketrans(',.', '.,'))])
        except Exception as exc: self.failure(exc)

    def write_pdf(self, path):
        write_project_pdf(path, self.current())

    def export_pdf(self):
        try:
            calculate(self.current())
            path, _ = QFileDialog.getSaveFileName(self, tr('Exportar ordem de projeto PDF'), tr('ordem-de-projeto.pdf'), 'PDF (*.pdf)', options=QFileDialog.DontUseNativeDialog)
            if path: self.write_pdf(path)
        except Exception as exc: self.failure(exc)

    def show_energy(self):
        from .classic_tools import EnergyDialog
        dialog = EnergyDialog(self)
        dialog.exec()

    def show_currency(self):
        from .classic_tools import CurrencyDialog
        try:
            result = calculate(self.current())
            dialog = CurrencyDialog(result.price, self)
            dialog.exec()
        except Exception as exc: self.failure(exc)

    def set_effect(self, key, enabled):
        self.settings.setValue(key, enabled)
        if key == 'roleta':
            self.price_label.set_animated(enabled)
        elif key == 'grafico':
            self.bar.set_animated(enabled)
        else:
            for panel in self.panels.values():
                panel.glow = enabled
                panel.update()

    def show_help(self):
        if self.help_dialog is None:
            self.help_dialog = HelpDialog(self)
        self.help_dialog.show()
        self.help_dialog.raise_()
        self.help_dialog.activateWindow()

    def show_about(self):
        if self.about_dialog is None:
            self.about_dialog = AboutDialog(self)
        self.about_dialog.show()
        self.about_dialog.raise_()
        self.about_dialog.activateWindow()

    def closeEvent(self, event):
        if not self.confirm_replace():
            event.ignore()
            return
        self.library.close()
        event.accept()
