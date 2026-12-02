"""Round-trip CSV for editable projects, distinct from the cost summary."""
import csv
import io
from .i18n import tr
from pathlib import Path

from .classic import ClassicQuote, FIELDS, get, put
from .storage import write_text_atomic

HEADER = ['Maker Price 3D', 'Orçamento', '1']
FIELD_PATHS = {path for path, _, _ in FIELDS}
META = ('title', 'client', 'notes')


def write_project_csv(path, quote):
    quote.validate()
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter=';')
    writer.writerow(HEADER)
    for key in META:
        writer.writerow([key, getattr(quote, key)])
    writer.writerow(['lucro.estado', quote.data['lucro']['estado']])
    for key, _, _ in FIELDS:
        writer.writerow([key, get(quote.data, key)])
    for row in quote.data['despesas']['tabela']:
        writer.writerow(['despesa', *row])
    write_text_atomic(path, '\ufeff' + stream.getvalue())


def read_project_csv(path):
    if Path(path).stat().st_size > 2_000_000:
        raise ValueError(tr('Arquivo de orçamento muito grande.'))
    quote = ClassicQuote()
    required = FIELD_PATHS.union(META, ['lucro.estado'])
    with open(path, encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, delimiter=';', strict=True)
        if next(reader, None) != HEADER:
            raise ValueError(tr('Selecione um CSV de projeto exportado pelo Maker Price 3D.'))
        for row in reader:
            if len(row) == 5 and row[0] == 'despesa':
                quote.data['despesas']['tabela'].append(row[1:])
                continue
            if len(row) != 2 or row[0] not in required:
                raise ValueError(tr('Linha de projeto inválida ({line}).').format(line=reader.line_num))
            key, value = row
            required.remove(key)
            if key in META:
                setattr(quote, key, value)
            elif key == 'lucro.estado':
                put(quote.data, key, int(value))
            else:
                put(quote.data, key, value)
    if required:
        raise ValueError(tr('Faltam campos no CSV de projeto.'))
    return quote.validate()
