"""Regression oracle executes original pure functions from the untouched Tk source."""
import ast
import __future__
from copy import deepcopy
import json
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import unittest
from makerprice.classic import (ClassicQuote, FIELDS, get, put, calculate, convert,
                               expense_row, expense_value, read_quote, energy_usage)
from makerprice.storage import Library, write_document

ROOT = Path(__file__).resolve().parents[1]


def original_functions(filename, names=None):
    module = ast.parse((ROOT / filename).read_text(encoding='utf-8'))
    definitions = []
    for cls in module.body:
        if isinstance(cls, ast.ClassDef):
            for node in cls.body:
                if isinstance(node, ast.FunctionDef) and ((names and node.name in names) or
                    (names is None and any(isinstance(d, ast.Name) and d.id=='staticmethod' for d in node.decorator_list))):
                    node.decorator_list = []
                    definitions.append(node)
    namespace = {}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), filename, 'exec', flags=__future__.annotations.compiler_flag), namespace)
    return namespace


def oracle(data):
    specs = [('Material', 'material_frame.py', 'material', 'calculo_gasto_material', ['resina','suporte','peso','custo_fixo']),
             ('Energia', 'gasto_energia_frame.py', 'energia', 'calculo_gasto_em_energia', ['impressao','lixa_retificadora','lavagem_cura','pintura'])]
    values = {}
    for label, filename, section, method, keys in specs:
        f = original_functions('interface_grafica/' + filename)
        values[label] = f[method](*(f['converter_float'](data[section][key]) for key in keys))
    f = original_functions('interface_grafica/desgaste_frame.py')
    raw = data['desgaste']
    args = [f['converter_float'](raw['preco_lcd']), f['converter_int'](raw['vida_util']), f['converter_int'](raw['tempo_total']),
            f['converter_float'](raw['preco_fep']), f['converter_int'](raw['durabilidade']), f['converter_para_porcentagem'](raw['porcentagem_area']),
            f['converter_float'](raw['manutencao_fixa_extra'])]
    values['Desgaste'] = f['calculo_desgaste'](*args)
    f = original_functions('interface_grafica/acabamento_frame.py')
    for label, group, method, keys, types in [
        ('Lavagem','lavagem','calculo_custo_total_lavagem',['custo_solvente','lavagens_por_peca','litros_usados'],['float','int','float']),
        ('Lixa','lixa','calculo_custo_total_lixa',['custo_de_ponta','vida_util_ponta','pontas_usadas'],['float','int','int']),
        ('Pintura','pintura','calculo_custo_total_pintura',['custo_unidade_tinta','ml_por_unidade','uso_de_tinta_medio'],['float','int','int'])]:
        values[label] = f[method](*(f['converter_'+typ](data['acabamento'][group][key]) for key,typ in zip(keys,types)))
    # The legacy table stores already rounded row totals.
    values['Despesas'] = sum((float(str(row[3]).replace('R$', '').replace(',', '.').strip()) for row in data['despesas']['tabela']), 0.0)
    f = original_functions('interface_grafica/logistica_frame.py')
    values['Logística'] = f['calculo_logistica'](*(f['converter_float'](data['logistica'][key]) for key in ['embrulho','descontos','impostos','frete']))
    f = original_functions('interface_grafica/mao_de_obra.py')
    values['Mão de obra'] = f['calculo_mao_de_obra'](*(f['converter_float'](data['mao_de_obra'][key]) for key in ['ganho_por_hora','horas_trabalhadas']))
    funcs = original_functions('controladores/operador.py', ['_soma_valores','_definir_sugestao'])
    state = SimpleNamespace(valores=values, lucro=float(data['lucro']['estado'])/100,
                            CORES={'vermelho':'#ff4c4c','laranja':'#ff9f43','verde':'#4cff4c','azul':'#4c9dff','amarelo':'#ffd24c'})
    funcs['_soma_valores'](state)
    funcs['_definir_sugestao'](state)
    return values, state


class CompatibilityTests(unittest.TestCase):
    def test_all_original_fields_are_present(self):
        original = original_functions('interface_grafica/menu_principal.py', ['_resetar_dados'])
        owner = SimpleNamespace()
        original['_resetar_dados'](owner)
        self.assertEqual(ClassicQuote().data, owner.dados_do_arquivo)
        self.assertEqual(len(FIELDS), 30)

    def assert_matches_original(self, q):
        expected, state = oracle(q.data)
        result = calculate(q)
        self.assertEqual(result.categories, expected)
        self.assertEqual(result.cost, state.total_gasto)
        self.assertEqual(result.profit, state.total_ganho)
        self.assertEqual(result.price, state.total_absoluto)
        self.assertEqual([result.suggestion, result.suggestion_color], state.sugestao)

    def test_realistic_fixture(self):
        q = read_quote(ROOT/'tests/fixtures/original_quote.json')
        self.assert_matches_original(q)
        self.assertEqual(q.data['despesas']['tabela'][0][3], 'R$ 6.00')

    def test_200_randomized_original_comparisons(self):
        rng = random.Random(319)
        for case in range(200):
            q = ClassicQuote()
            for path, _, kind in FIELDS:
                options = ['', '0', '1', '-1', '12,5', '12.5', 'abc', str(rng.randint(1,25))]
                put(q.data, path, rng.choice(options))
            q.data['lucro']['estado'] = rng.randint(0,100)
            q.data['despesas']['tabela'] = [expense_row('Luvas','EPI',rng.randint(0,8),str(rng.random()*10))]
            with self.subTest(case=case): self.assert_matches_original(q)

    def test_fep_area_and_zero_denominators(self):
        q = ClassicQuote()
        q.data['desgaste'] = dict(preco_lcd='600', vida_util='2000', tempo_total='5', preco_fep='60',
                                  durabilidade='100', porcentagem_area='50', manutencao_fixa_extra='2')
        self.assertEqual(calculate(q).categories['Desgaste'], ((600/2000)*5)+((60/100)*(0.5+0.33))+2)
        q.data['desgaste']['vida_util'] = '0'
        self.assertEqual(calculate(q).categories['Desgaste'], 0)
        self.assert_matches_original(q)

    def test_limits_discount_and_suggestion_thresholds(self):
        q = ClassicQuote()
        q.data['material']['custo_fixo'] = '100'
        q.data['logistica']['descontos'] = '10'
        q.data['lucro']['estado'] = 30
        self.assertEqual(calculate(q).price,117)
        for percent in [0,10,11,30,31,60,61,100]:
            q.data['lucro']['estado'] = percent
            self.assert_matches_original(q)
        q.data['material']['custo_fixo'] = '20000'
        self.assertEqual(calculate(q).price,39980)
        q.data['material']['custo_fixo'] = '6000000000'
        self.assertEqual(calculate(q).price,9_999_999_999.00)
        self.assertTrue(calculate(q).capped)

    def test_expenses_quantity_rounding_and_zero(self):
        self.assertEqual(expense_row('x','y','3','1,335'), ['x','y','3','R$ 4.00'])
        self.assertEqual(expense_row('x','y','0','20')[3], 'R$ 0.00')

    def test_energy(self):
        self.assertEqual(energy_usage('200','120','30','0,95'), (12.0,11.399999999999999,0.38))
        for args in [('',1,1,1),(-1,1,1,1),('nan',1,1,1)]:
            with self.assertRaises(ValueError): energy_usage(*args)

    def test_invalid_documents(self):
        for raw in [[], {}, {'schema_version':2}]:
            with self.assertRaises(ValueError): ClassicQuote.from_document(raw)
        q = ClassicQuote()
        q.data['material']['resina'] = 'nan'
        with self.assertRaises(ValueError): q.validate()

    def test_roundtrip_all_fields_and_library(self):
        q = read_quote(ROOT/'tests/fixtures/original_quote.json')
        q.title, q.client, q.notes = 'Miniatura', 'Cliente', 'Pintura fosca'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'saved.json'
            write_document(path,q)
            self.assertEqual(read_quote(path),q)
            data = json.loads(path.read_text(encoding='utf-8'))
            data.pop('_studio')
            self.assertEqual(data, q.data)
            lib = Library(Path(folder)/'original.sqlite3', loader=ClassicQuote.from_document)
            try:
                key = lib.save(q)
                self.assertEqual(lib.get(key),q)
            finally: lib.close()
