"""Auxiliary Qt tools corresponding to the original energy/currency windows."""
import json
import math
from .i18n import tr
from PySide6.QtCore import QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QComboBox, QHBoxLayout, QGridLayout
from .classic import energy_usage
from .theme import label, button
from PySide6.QtWidgets import QListWidget


class EnergyDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.result = None
        self.setWindowTitle(tr('Calculadora de consumo de energia'))
        self.resize(450, 420)
        box = QVBoxLayout(self)
        box.addWidget(label('Consumo de energia', 'heading'))
        form = QFormLayout()
        self.edits = []
        for caption in ('Potência (W)', 'Minutos por dia', 'Dias de uso por mês', 'Valor do kWh (R$)'):
            edit = QLineEdit()
            edit.setMaxLength(40)
            edit.textChanged.connect(self.clear_result)
            self.edits.append(edit)
            form.addRow(tr(caption), edit)
        box.addLayout(form)
        box.addWidget(button('Calcular', self.compute, True))
        self.output = label('Preencha os quatro campos.', 'muted', True)
        box.addWidget(self.output)
        self.target = QComboBox()
        self.target.addItems([tr(item) for item in ['Impressão', 'Lixa / Retificadora', 'Lavagem / Cura UV', 'Pintura / Aerógrafo']])
        self.period = QComboBox()
        self.period.addItems([tr(item) for item in ['Aplicar custo diário', 'Aplicar custo mensal']])
        box.addWidget(self.target)
        row = QHBoxLayout()
        row.addWidget(self.period)
        row.addWidget(button('Aplicar', self.apply))
        box.addLayout(row)

    def clear_result(self):
        self.result = None
        self.output.setText(tr('Clique em Calcular para atualizar os resultados.'))

    def compute(self):
        try:
            self.result = energy_usage(*(edit.text() for edit in self.edits))
            monthly, month_cost, day_cost = self.result
            self.output.setText(f"{tr('Consumo')}: {monthly:.2f} kWh\n{tr('Custo mensal')}: R$ {month_cost:.2f}\n{tr('Custo diário')}: R$ {day_cost:.2f}".replace('.', ','))
        except (ValueError, OverflowError):
            self.result = None
            self.output.setText(tr('Preencha todos os campos corretamente, com números não negativos.'))

    def apply(self):
        self.compute()
        if self.result is None: return
        keys = ['impressao', 'lixa_retificadora', 'lavagem_cura', 'pintura']
        value = self.result[2] if self.period.currentIndex() == 0 else self.result[1]
        self.owner.fields['energia.' + keys[self.target.currentIndex()]].setText(f'{value:.2f}'.replace('.', ','))
        self.accept()


class CurrencyDialog(QDialog):
    def __init__(self, value, owner, endpoint='https://api.exchangerate-api.com/v4/latest/BRL'):
        super().__init__(owner)
        self.value = value
        self.setWindowTitle(tr('Conversor de moedas'))
        self.resize(420, 390)
        box = QVBoxLayout(self)
        box.addWidget(label('Cotações', 'heading'))
        box.addWidget(label(f"{tr('Valor base')}: R$ {value:.2f}".replace('.', ',')))
        self.status = label('Consultando cotações…', 'muted', True)
        box.addWidget(self.status)
        self.labels = {}
        grid = QGridLayout()
        for i, code in enumerate(['USD','EUR','GBP','JPY','AUD','CAD','CHF','CNY','ARS','BTC']):
            text = label(code + ': —')
            grid.addWidget(text, i//2, i%2)
            self.labels[code] = text
        box.addLayout(grid)
        box.addWidget(label('Consulta online somente ao abrir esta janela. Valores são indicativos; moedas ausentes no serviço ficam sem cotação.', 'muted', True))
        box.addWidget(label('Moedas manuais', 'heading'))
        self.settings = owner.settings
        try:
            self.manual = json.loads(self.settings.value('moedas/manuais', '{}'))
        except (ValueError, TypeError):
            self.manual = {}
        self.manual_list = QListWidget()
        self.manual_list.setMaximumHeight(95)
        self.manual_list.currentRowChanged.connect(self.select_manual)
        box.addWidget(self.manual_list)
        form = QFormLayout()
        self.code = QLineEdit()
        self.code.setMaxLength(20)
        self.rate = QLineEdit()
        form.addRow(tr('Nome ou sigla'), self.code)
        form.addRow(tr('Unidades da moeda por R$ 1'), self.rate)
        box.addLayout(form)
        actions = QHBoxLayout()
        actions.addWidget(button('Adicionar / atualizar', self.save_manual))
        actions.addWidget(button('Remover selecionada', self.remove_manual))
        box.addLayout(actions)
        self.feedback = label('', 'muted')
        box.addWidget(self.feedback)
        self.refresh_manual()
        self.manager = QNetworkAccessManager(self)
        request = QNetworkRequest(QUrl(endpoint))
        request.setTransferTimeout(8000)
        self.reply = self.manager.get(request)
        self.reply.finished.connect(self.rates_ready)

    def refresh_manual(self):
        self.manual_list.clear()
        for code, rate in self.manual.items():
            amount = format(self.value * rate, ',.2f').translate(str.maketrans(',.', '.,'))
            self.manual_list.addItem(f'{code}  {amount}')

    def select_manual(self, index):
        if 0 <= index < len(self.manual):
            code = list(self.manual)[index]
            self.code.setText(code)
            self.rate.setText(str(self.manual[code]).replace('.', ','))

    def persist_manual(self):
        self.settings.setValue('moedas/manuais', json.dumps(self.manual))
        self.refresh_manual()

    def save_manual(self):
        code = self.code.text().strip().upper()
        try:
            rate = float(self.rate.text().strip().replace(',', '.'))
            if not code or not math.isfinite(rate) or rate <= 0 or not math.isfinite(rate*self.value):
                raise ValueError
        except ValueError:
            self.feedback.setText(tr('Informe um nome e uma cotação positiva.'))
            return
        self.manual[code] = rate
        self.persist_manual()
        self.feedback.setText(tr('{code} salva.').format(code=code))

    def remove_manual(self):
        index = self.manual_list.currentRow()
        if index >= 0:
            del self.manual[list(self.manual)[index]]
            self.persist_manual()
            self.code.clear()
            self.rate.clear()
            self.feedback.setText(tr('Moeda removida.'))

    def rates_ready(self):
        reply = self.reply
        try:
            if reply.error() != QNetworkReply.NoError:
                raise ValueError(tr('Não foi possível consultar. Confira sua conexão.'))
            payload = json.loads(bytes(reply.readAll()))
            rates = payload.get('rates', {}) if isinstance(payload, dict) else {}
            if not isinstance(rates, dict) or not rates:
                raise ValueError(tr('O serviço não retornou cotações válidas.'))
            for code, widget in self.labels.items():
                try:
                    rate = float(rates[code])
                    if not math.isfinite(rate) or rate <= 0: continue
                    converted = self.value * rate
                    widget.setText(code + ': ' + (f'{converted:.0f}' if code == 'JPY' else f'{converted:.2f}').replace('.', ','))
                except (KeyError, TypeError, ValueError):
                    continue
            self.status.setText(tr('Cotações recebidas do serviço. Data: {date}').format(date=payload.get('date', tr('não informada'))))
        except (ValueError, TypeError) as exc:
            self.status.setText(str(exc))
        finally:
            self.reply = None
            reply.deleteLater()

    def done(self, code):
        if self.reply and self.reply.isRunning():
            self.reply.abort()
        super().done(code)
