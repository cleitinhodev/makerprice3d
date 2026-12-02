"""Printable project order for the classic calculator."""
from .i18n import tr
from datetime import date
from html import escape

from PySide6.QtCore import QIODevice, QMarginsF, QRectF, QSaveFile, QSizeF, Qt
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QTextDocument

from .classic import FIELDS, LIMIT, calculate, expense_value, get, money
from .guide import SECTIONS


def plain(value):
    return escape(str(value)).replace('\r\n', '\n').replace('\n', '<br>')


# Map each field group to the identically calculated dashboard subtotal.
GROUPS = (
    ('material', 'Material'), ('energia', 'Energia'), ('desgaste', 'Desgaste'),
    ('acabamento.lavagem', 'Lavagem'), ('acabamento.lixa', 'Lixa'),
    ('acabamento.pintura', 'Pintura'), ('logistica', 'Logística'), ('mao_de_obra', 'Mão de obra'),
)


def table(headers, rows, widths):
    head = ''.join(f'<td width="{width}%" bgcolor="#e3eeed"><b>{tr(title)}</b></td>'
                   for title, width in zip(headers, widths))
    body = []
    for index, row in enumerate(rows):
        background = '#f4f7f8' if index % 2 == 0 else '#ffffff'
        cells = ''.join(f'<td width="{width}%" bgcolor="{background}">{value}</td>'
                        for value, width in zip(row, widths))
        body.append(f'<tr>{cells}</tr>')
    return (f'<table width="100%" cellspacing="0" cellpadding="3"><thead><tr>{head}</tr></thead>'
            + ''.join(body) + '</table>')


def production_table(quote, result):
    groups = []
    for index, (prefix, category) in enumerate(GROUPS):
        fields = [(label, get(quote.data, path).strip()) for path, label, _ in FIELDS
                  if path.startswith(prefix + '.') and get(quote.data, path).strip()]
        if not fields:
            continue
        background = '#f1f6f6' if index % 2 == 0 else '#ffffff'
        span = len(fields)
        for number, (label, value) in enumerate(fields):
            cells = f'<td>{plain(tr(label))}</td><td>{plain(value)}</td>'
            if number == 0:
                cells = (f'<td rowspan="{span}"><b>{tr(category)}</b></td>' + cells +
                         f'<td rowspan="{span}" align="right"><b>{money(result.categories[category])}</b></td>')
            groups.append(f'<tr bgcolor="{background}">{cells}</tr>')
    if not groups:
        return f'<p>{tr("Nenhum campo de produção preenchido.")}</p>'
    headings = (('Etapa', 19), ('Campo e unidade', 39), ('Valor informado', 22), ('Subtotal', 20))
    head = ''.join(f'<td width="{width}%" bgcolor="#dcebe8"><b>{tr(name)}</b></td>' for name, width in headings)
    return (f'<table width="100%" cellspacing="0" cellpadding="1"><thead><tr>{head}</tr></thead>'
            + ''.join(groups) + '</table>')


def order_html(quote, result, issued):
    identity = table(('Projeto', 'Cliente', 'Emissão'),
                     [(plain(quote.title.strip() or tr('Sem título')), plain(quote.client.strip() or tr('Não informado')),
                       issued.strftime('%d/%m/%Y'))], (44, 36, 20))
    summary = table(('Total gasto', tr('Lucro sobre o custo ({percent}%)').format(percent=quote.data['lucro']['estado']), 'Preço final'),
                    [(money(result.cost), money(result.profit),
                      f'<b style="color:#126453; font-size:13pt">{money(result.price)}</b>')], (28, 36, 36))

    details = production_table(quote, result)
    expenses = quote.data['despesas']['tabela']
    expense_table = ''
    if expenses:
        rows = ((plain(row[0]), plain(row[1]), plain(row[2]), money(expense_value(row))) for row in expenses)
        expense_table = (f'<h2>{tr("Despesas adicionais")}</h2>' +
                         table(('Item', 'Tipo', 'Quantidade', 'Valor da linha'), rows, (40, 23, 15, 22)) +
                         f'<p align="right"><b>{tr("Subtotal de despesas")} &nbsp; {money(result.categories["Despesas"])}</b></p>')
    notes = plain(quote.notes.strip()) or tr('Condições e prazo a combinar.')
    # The same expressions are shown in the application's F1 guide.
    explanations = {
        'Material': 'Converte gramas em quilos e acrescenta a resina dos suportes. Se o peso já os inclui, use 0% de suportes.',
        'Gasto em energia': 'Os quatro campos já estão em reais. Para estimar o custo de um equipamento, multiplique a potência em kW pelo tempo em horas e pela tarifa em R$/kWh.',
        'Desgaste': 'Rateia a tela por hora e o filme por impressão e área usada. O fator 0,33 é fixo. Se a vida útil do LCD ou a durabilidade do FEP for zero, o bloco inteiro vale zero.',
        'Acabamento · Lavagem': 'Distribui o custo do solvente entre reutilizações e considera os litros usados.',
        'Acabamento · Lixa': 'Atribui à peça a fração da vida útil das pontas utilizadas.',
        'Acabamento · Pintura': 'Cobra apenas a fração do frasco utilizada na peça.',
        'Despesas': 'Cada linha é arredondada para centavos antes da soma. O valor da linha já inclui a quantidade.',
        'Logística': 'O desconto reduz o custo antes do lucro, mesmo quando informado com sinal negativo. O subtotal pode ser negativo.',
        'Mão de obra': 'Remunera as horas de trabalho investidas na peça e faz parte do custo de produção.',
        'Total e lucro': 'O acréscimo incide sobre o custo. O custo tem piso zero e o preço final é limitado a {limit}. Ao atingir o teto, o lucro fica limitado à diferença restante.',
    }
    formulas = [(tr(title), f'<b>{tr(formula)}</b><br>{tr(explanations[title]).format(limit=money(LIMIT))}')
                for title, _, formula, _ in SECTIONS if title in explanations]
    appendix = table(('Etapa', 'Fórmula e critério de cálculo'), formulas, (23, 77))
    return f"""<html><head><style>
        body {{font-family:Arial,sans-serif; font-size:9pt; color:#203747}}
        h1 {{font-size:18pt; color:#153e43; margin:0}}
        h2 {{font-size:12pt; color:#126453; margin-top:8px; margin-bottom:3px}}
        p {{margin:4px 0}} td {{vertical-align:middle}}
        .small td, .small p {{font-size:8pt}}
        </style></head><body>
        <h1 align="center">Maker Price 3D</h1>
        <p align="center" style="color:#43716f; margin-bottom:8px">{tr('Ordem de projeto').upper()}</p>
        {identity}
        <h2>{tr('Resumo financeiro')}</h2>{summary}
        <h2>{tr('Especificações de produção')}</h2>{details}
        {expense_table}
        <h2>{tr('Observações e condições')}</h2><p>{notes}</p>
        <h2>{tr('Memória de cálculo')}</h2>
        <div class="small">{appendix}<p>{tr('Os valores exibidos têm duas casas decimais. Os subtotais mantêm a precisão interna até a exibição, exceto nas linhas de despesas. No acabamento, um divisor zero é tratado como 1.')}</p></div></body></html>"""


def write_project_pdf(path, quote):
    result = calculate(quote)
    output = QSaveFile(str(path))
    if not output.open(QIODevice.WriteOnly):
        raise OSError(output.errorString())
    writer = QPdfWriter(output)
    writer.setTitle(f"{tr('Ordem de projeto')} — {quote.title or tr('Sem título')}")
    writer.setCreator('Maker Price 3D')
    writer.setResolution(96)
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(15, 13, 15, 12), QPageLayout.Millimeter)
    document = QTextDocument()
    document.documentLayout().setPaintDevice(writer)
    document.setDocumentMargin(1)
    width, height = writer.width(), writer.height()
    content_height = height - 28
    document.setPageSize(QSizeF(width, content_height))
    document.setHtml(order_html(quote, result, date.today()))
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(tr('Não foi possível iniciar a gravação do PDF.'))
    try:
        count = document.pageCount()
        for page in range(count):
            if page and not writer.newPage():
                raise OSError(tr('Não foi possível gravar a página seguinte.'))
            top = page * content_height
            painter.save()
            painter.translate(0, -top)
            document.drawContents(painter, QRectF(0, top, width, content_height))
            painter.restore()
            painter.setPen(QColor('#c5d6d6'))
            painter.drawLine(0, height - 23, width, height - 23)
            painter.setPen(QColor('#45666b'))
            painter.setFont(QFont('Arial', 8))
            footer = QRectF(0, height - 20, width, 19)
            painter.drawText(footer, Qt.AlignLeft | Qt.AlignVCenter, 'Maker Price 3D  /  ' + tr('Ordem de projeto'))
            painter.drawText(footer, Qt.AlignRight | Qt.AlignVCenter, tr('Página {page} de {count}').format(page=page + 1, count=count))
    finally:
        painter.end()
    # Finish the PDF trailer before committing the temporary file.
    del document, writer
    if not output.commit():
        raise OSError(output.errorString())
