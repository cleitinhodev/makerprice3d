"""Original Maker Price 3D fields and arithmetic, independent of Tk/Qt.

Reference: main at efb7ea396973b47fcdff0cbefc9132c605dc262f.
Compatibility includes the original converters, rounding of expense rows,
zero-division fallbacks, price ceiling, discount order and markup semantics.
"""
from .i18n import tr
from copy import deepcopy
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

LIMIT = 9_999_999_999.00
# path, visible label, original conversion rule
FIELDS = [
 ('material.resina', 'Resina 1 kg (R$)', 'float'),
 ('material.suporte', 'Suportes (%)', 'float'),
 ('material.peso', 'Peso da peça (g)', 'float'),
 ('material.custo_fixo', 'Custo fixo (R$)', 'float'),
 ('energia.impressao', 'Impressão (R$)', 'float'),
 ('energia.lixa_retificadora', 'Lixa / Retificadora (R$)', 'float'),
 ('energia.lavagem_cura', 'Lavagem / Cura UV (R$)', 'float'),
 ('energia.pintura', 'Pintura / Aerógrafo (R$)', 'float'),
 ('desgaste.preco_lcd', 'Preço LCD (R$)', 'float'),
 ('desgaste.vida_util', 'Vida útil (h)', 'int0'),
 ('desgaste.tempo_total', 'Tempo total (h)', 'int0'),
 ('desgaste.preco_fep', 'Preço FEP (R$)', 'float'),
 ('desgaste.durabilidade', 'Durabilidade (qnt)', 'int0'),
 ('desgaste.porcentagem_area', 'Área (%)', 'percent'),
 ('desgaste.manutencao_fixa_extra', 'Manutenção fixa / extra (R$)', 'float'),
 ('acabamento.lavagem.custo_solvente', 'Solvente 1 L (R$)', 'float'),
 ('acabamento.lavagem.lavagens_por_peca', 'Qnt. lavagens / 1 L', 'int1'),
 ('acabamento.lavagem.litros_usados', 'Total usado (L)', 'float'),
 ('acabamento.lixa.custo_de_ponta', 'Custo de ponta (R$)', 'float'),
 ('acabamento.lixa.vida_util_ponta', 'Vida útil (qnt)', 'int1'),
 ('acabamento.lixa.pontas_usadas', 'Pontas usadas (qnt)', 'int1'),
 ('acabamento.pintura.custo_unidade_tinta', 'Custo unidade (R$)', 'float'),
 ('acabamento.pintura.ml_por_unidade', 'ml / Unidade', 'int1'),
 ('acabamento.pintura.uso_de_tinta_medio', 'Uso médio (ml)', 'int1'),
 ('logistica.embrulho', 'Embrulho (R$)', 'float'),
 ('logistica.descontos', 'Descontos (R$)', 'float'),
 ('logistica.impostos', 'Impostos (R$)', 'float'),
 ('logistica.frete', 'Frete (R$)', 'float'),
 ('mao_de_obra.ganho_por_hora', 'Ganho por hora (R$)', 'float'),
 ('mao_de_obra.horas_trabalhadas', 'Horas trabalhadas', 'float'),
]
CATEGORY_COLORS = {
 'Material': '#ff4c4c', 'Energia': '#4cff4c', 'Desgaste': '#7777ff',
 'Lavagem': '#ffd24c', 'Lixa': '#ff7afc', 'Pintura': '#4cfff6',
 'Despesas': '#f26522', 'Logística': '#b187ff', 'Mão de obra': '#4cff9d', 'Lucro': '#ff4c9d',
}


def put(data, path, value):
    parts = path.split('.')
    for key in parts[:-1]:
        data = data.setdefault(key, {})
    data[parts[-1]] = value


def get(data, path):
    for key in path.split('.'):
        data = data[key]
    return data


def blank():
    data = {}
    for path, _, _ in FIELDS:
        put(data, path, '')
    data['despesas'] = {'tabela': []}
    data['lucro'] = {'estado': 0}
    return data


def convert(text, kind='float'):
    if kind == 'float':
        try:
            return float(text.strip().replace(',', '.')) if text.strip() else 0.0
        except ValueError:
            return 0.0
    if kind == 'percent':
        try:
            return float(text) / 100 if text else 1.0
        except ValueError:
            return 1.0
    fallback = 1 if kind == 'int1' else 0
    try:
        return int(text) if text else fallback
    except ValueError:
        return fallback


def bounded(value, lower=0):
    return max(lower, min(value, LIMIT))


def money(value):
    return 'R$ ' + f'{value:,.2f}'.translate(str.maketrans(',.', '.,'))


def expense_row(name, kind, quantity, unit_value):
    qty = abs(convert(str(quantity), 'int1'))
    value = abs(convert(str(unit_value)))
    return [str(name), str(kind), str(qty), f'R$ {(value * qty):.2f}']


def expense_value(row):
    return float(str(row[3]).replace('R$', '').replace(',', '.').strip())


@dataclass
class ClassicQuote:
    data: dict = field(default_factory=blank)
    title: str = 'Sem título'
    client: str = ''
    notes: str = ''

    def validate(self):
        def check_shape(value, expected, path=''):
            if not isinstance(value, dict) or set(value) != set(expected):
                raise ValueError(tr('Arquivo original incompleto ou inválido: {path}.').format(path=path or tr("raiz")))
            for key, child in expected.items():
                if isinstance(child, dict):
                    check_shape(value[key], child, path + key + '.')
        check_shape(self.data, blank())
        for path, _, kind in FIELDS:
            raw = get(self.data, path)
            if not isinstance(raw, str) or len(raw) > 40:
                raise ValueError(tr('Valor inválido em {path}.').format(path=path))
            # Original malformed-text fallbacks are preserved, but NaN/Inf and
            # extreme numeric input must not contaminate Qt geometry/JSON.
            try:
                value = float(raw.strip().replace(',', '.'))
            except ValueError:
                continue
            if not math.isfinite(value) or abs(value) > 1e12:
                raise ValueError(tr('Número fora do intervalo aceito em {path}.').format(path=path))
        state = self.data['lucro']['estado']
        if type(state) is not int or not 0 <= state <= 100:
            raise ValueError(tr('Lucro deve ser um inteiro entre 0 e 100%.'))
        table = self.data['despesas']['tabela']
        if not isinstance(table, list) or len(table) > 10000:
            raise ValueError(tr('Tabela de despesas inválida.'))
        for row in table:
            if not isinstance(row, (list, tuple)) or len(row) != 4:
                raise ValueError(tr('Cada despesa precisa de nome, tipo, quantidade e valor.'))
            if any(not isinstance(x, (str, int, float)) or isinstance(x, bool) for x in row):
                raise ValueError(tr('Despesa com conteúdo inválido.'))
            if any(len(str(x)) > 1000 for x in row):
                raise ValueError(tr('Despesa com conteúdo muito longo.'))
            try:
                qty = int(row[2])
                value = expense_value(row)
            except (ValueError, TypeError, OverflowError):
                raise ValueError(tr('Quantidade ou valor inválido na tabela de despesas.')) from None
            if qty < 0 or qty > 1e9 or not math.isfinite(value) or abs(value) > 1e12:
                raise ValueError(tr('Despesa fora do intervalo aceito.'))
        if any(not isinstance(v, str) or len(v) > 20000 for v in (self.title, self.client, self.notes)):
            raise ValueError(tr('Dados do projeto inválidos.'))
        return self

    def document(self):
        self.validate()
        result = deepcopy(self.data)
        result['_studio'] = {'version': 3, 'title': self.title, 'client': self.client, 'notes': self.notes}
        return result

    @classmethod
    def from_document(cls, raw):
        if not isinstance(raw, dict):
            raise ValueError(tr('Arquivo de orçamento inválido.'))
        if raw.get('schema_version') == 2:
            raise ValueError(tr('Este arquivo usa as fórmulas da preview de lotes. Use a preview de lotes para abrir esse formato.'))
        data = deepcopy(raw)
        meta = data.pop('_studio', {})
        if not isinstance(meta, dict) or (meta and meta.get('version') != 3):
            raise ValueError(tr('Versão de orçamento não suportada.'))
        return cls(data, meta.get('title', 'Sem título'), meta.get('client', ''), meta.get('notes', '')).validate()


def read_quote(path):
    if Path(path).stat().st_size > 2_000_000:
        raise ValueError(tr('Arquivo de orçamento muito grande.'))
    with open(path, encoding='utf-8') as stream:
        data = json.load(stream)
    quote = ClassicQuote.from_document(data)
    if '_studio' not in data:
        quote.title = Path(path).stem
    return quote


@dataclass(frozen=True)
class ClassicResult:
    categories: dict
    cost: float
    profit: float
    price: float
    suggestion: str
    suggestion_color: str
    capped: bool


def calculate(q):
    q.validate()
    d = q.data
    values = {path: convert(get(d, path), kind) for path, _, kind in FIELDS}
    def v(path): return values[path]
    m = lambda key: v('material.' + key)
    material = bounded(((m('peso') / 1000) * m('resina')) * (1 + m('suporte') / 100) + m('custo_fixo'))
    energy = bounded(sum(v('energia.' + key) for key in ('impressao', 'lixa_retificadora', 'lavagem_cura', 'pintura')))
    w = lambda key: v('desgaste.' + key)
    try:
        wear = (((w('preco_lcd') / w('vida_util')) * w('tempo_total')) +
                ((w('preco_fep') / w('durabilidade')) * (w('porcentagem_area') + 0.33)) + w('manutencao_fixa_extra'))
    except ZeroDivisionError:
        wear = 0.0
    f = lambda key: v('acabamento.' + key)
    washing = bounded((f('lavagem.custo_solvente') / (f('lavagem.lavagens_por_peca') or 1)) * f('lavagem.litros_usados'))
    sanding = bounded((f('lixa.custo_de_ponta') / (f('lixa.vida_util_ponta') or 1)) * f('lixa.pontas_usadas'))
    painting = bounded((f('pintura.custo_unidade_tinta') * f('pintura.uso_de_tinta_medio')) / (f('pintura.ml_por_unidade') or 1))
    expenses = sum((expense_value(row) for row in d['despesas']['tabela']), 0.0)
    l = lambda key: v('logistica.' + key)
    logistics = bounded((l('embrulho') + l('impostos') + l('frete')) - abs(l('descontos')), -LIMIT)
    labor = bounded(v('mao_de_obra.ganho_por_hora') * v('mao_de_obra.horas_trabalhadas'))
    categories = dict(zip(list(CATEGORY_COLORS)[:-1], (material, energy, bounded(wear), washing, sanding, painting, expenses, logistics, labor)))
    cost = max(0.0, min(LIMIT, sum(categories.values())))
    markup = float(d['lucro']['estado']) / 100
    profit = cost * markup
    if cost + profit > LIMIT:
        profit = LIMIT - cost
    percentage = markup * 100
    if percentage <= 10:
        suggestion, color = 'Baixo', '#ff9f43'
    elif percentage <= 30:
        suggestion, color = 'Ideal', '#4cff4c'
    elif percentage <= 60:
        suggestion, color = 'Alto', '#4c9dff'
    else:
        suggestion, color = 'Muito Alto', '#ffd24c'
    capped = any(value >= LIMIT for value in categories.values()) or sum(categories.values()) >= LIMIT or cost * (1 + markup) >= LIMIT
    return ClassicResult(categories, cost, profit, cost + profit, suggestion, color, capped)


def energy_usage(power, minutes, days, rate):
    values = [float(str(value).strip().replace(',', '.')) for value in (power, minutes, days, rate)]
    if any(not math.isfinite(v) or v < 0 or v > 1e12 for v in values):
        raise ValueError(tr('Preencha os quatro campos com números não negativos.'))
    power, minutes, days, rate = values
    hours = minutes / 60
    daily = (power * hours) / 1000
    monthly = daily * days
    return monthly, monthly * rate, daily * rate
