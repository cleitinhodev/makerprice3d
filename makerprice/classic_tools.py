"""Auxiliary Qt tools corresponding to the original energy/currency windows."""
import json
import math
from PySide6.QtCore import QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QComboBox, QHBoxLayout, QGridLayout
from .classic import energy_usage
from .ui import label, button


class EnergyDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.result = None
        self.setWindowTitle('Calculadora de consumo de energia')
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
            form.addRow(caption, edit)
        box.addLayout(form)
        box.addWidget(button('Calcular', self.compute, True))
        self.output = label('Preencha os quatro campos.', 'muted', True)
        box.addWidget(self.output)
        self.target = QComboBox()
        self.target.addItems(['Impressão', 'Lixa / Retificadora', 'Lavagem / Cura UV', 'Pintura / Aerógrafo'])
        self.period = QComboBox()
        self.period.addItems(['Aplicar custo diário', 'Aplicar custo mensal'])
        box.addWidget(self.target)
        row = QHBoxLayout()
        row.addWidget(self.period)
        row.addWidget(button('Aplicar', self.apply))
        box.addLayout(row)

    def clear_result(self):
        self.result = None
        self.output.setText('Clique em Calcular para atualizar os resultados.')

    def compute(self):
        try:
            self.result = energy_usage(*(edit.text() for edit in self.edits))
            monthly, month_cost, day_cost = self.result
            self.output.setText(f'Consumo: {monthly:.2f} kWh\nCusto mensal: R$ {month_cost:.2f}\nCusto diário: R$ {day_cost:.2f}'.replace('.', ','))
        except (ValueError, OverflowError):
            self.result = None
            self.output.setText('Preencha todos os campos corretamente, com números não negativos.')

    def apply(self):
        self.compute()
        if self.result is None: return
        keys = ['impressao', 'lixa_retificadora', 'lavagem_cura', 'pintura']
        value = self.result[2] if self.period.currentIndex() == 0 else self.result[1]
        self.owner.fields['energia.' + keys[self.target.currentIndex()]].setText(f'{value:.2f}'.replace('.', ','))
        self.accept()


class CurrencyDialog(QDialog):
    def __init__(self, value, owner):
        super().__init__(owner)
        self.value = value
        self.setWindowTitle('Conversor de moedas')
        self.resize(420, 390)
        box = QVBoxLayout(self)
        box.addWidget(label('Cotações', 'heading'))
        box.addWidget(label(f'Valor base: R$ {value:.2f}'.replace('.', ',')))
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
        self.manager = QNetworkAccessManager(self)
        self.manager.finished.connect(self.finished)
        request = QNetworkRequest(QUrl('https://api.exchangerate-api.com/v4/latest/BRL'))
        request.setTransferTimeout(8000)
        self.reply = self.manager.get(request)

    def finished(self, reply):
        try:
            if reply.error() != QNetworkReply.NoError:
                raise ValueError('Não foi possível consultar. Confira sua conexão.')
            payload = json.loads(bytes(reply.readAll()))
            rates = payload.get('rates', {})
            if not isinstance(rates, dict) or not rates:
                raise ValueError('O serviço não retornou cotações válidas.')
            for code, widget in self.labels.items():
                try:
                    rate = float(rates[code])
                    if not math.isfinite(rate) or rate <= 0: continue
                    converted = self.value * rate
                    widget.setText(code + ': ' + (f'{converted:.0f}' if code == 'JPY' else f'{converted:.2f}').replace('.', ','))
                except (KeyError, TypeError, ValueError):
                    continue
            self.status.setText('Cotações recebidas do serviço. Data: ' + str(payload.get('date', 'não informada')))
        except (ValueError, TypeError) as exc:
            self.status.setText(str(exc))
        finally:
            self.reply = None
            reply.deleteLater()

    def done(self, code):
        if self.reply and self.reply.isRunning():
            self.reply.abort()
        super().done(code)
