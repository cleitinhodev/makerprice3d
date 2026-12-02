"""Field descriptions and the in-app pricing guide."""
from .i18n import tr
from html import escape

from .classic import FIELDS

FIELD_TIPS = {
    'material.resina': 'Valor médio que você paga por 1 kg de resina.',
    'material.suporte': 'Porcentagem de resina adicional usada nos suportes da peça.',
    'material.peso': 'Peso da peça em gramas. Se o peso já inclui os suportes, deixe Suportes em 0% para contá-los uma única vez.',
    'material.custo_fixo': 'Valor fixo que o vendedor acrescenta ao custo do material (opcional).',
    'energia.impressao': 'Gasto total de energia da impressora 3D para produzir esta peça.',
    'energia.lixa_retificadora': 'Gasto de energia com lixadeiras, retificadoras ou furadeiras usadas nesta peça.',
    'energia.lavagem_cura': 'Gasto de energia com as máquinas de lavagem e a iluminação da estação de cura UV.',
    'energia.pintura': 'Gasto de energia com compressores de ar para aerógrafos ou com secadores.',
    'desgaste.preco_lcd': 'Preço médio de uma tela LCD nova para sua impressora 3D.',
    'desgaste.vida_util': 'Vida útil estimada da tela LCD, em horas. Consulte a informação do fabricante.',
    'desgaste.tempo_total': 'Total de horas de impressão desta peça. Se ela exigiu várias impressões, some os tempos.',
    'desgaste.preco_fep': 'Preço médio de um filme FEP novo para sua impressora 3D.',
    'desgaste.durabilidade': 'Quantidade média de impressões que o FEP suporta até precisar de troca.',
    'desgaste.porcentagem_area': 'Porcentagem média da área do FEP usada pela peça nesta impressão.',
    'desgaste.manutencao_fixa_extra': 'Custo adicional de manutenção atribuído à peça, como parafusos ou película (opcional).',
    'acabamento.lavagem.custo_solvente': 'Preço médio de 1 litro de solvente para resina, como álcool isopropílico.',
    'acabamento.lavagem.lavagens_por_peca': 'Quantidade média de lavagens que 1 litro de solvente rende até perder a eficiência.',
    'acabamento.lavagem.litros_usados': 'Quantidade de solvente, em litros, usada na lavagem desta peça.',
    'acabamento.lixa.custo_de_ponta': 'Preço médio de uma ponteira ou lixa nova para seu equipamento.',
    'acabamento.lixa.vida_util_ponta': 'Quantidade média de usos até a ponteira ou lixa precisar de troca.',
    'acabamento.lixa.pontas_usadas': 'Quantidade de ponteiras ou lixas usadas nesta peça.',
    'acabamento.pintura.custo_unidade_tinta': 'Preço médio de uma unidade de tinta, como um frasco ou pote.',
    'acabamento.pintura.ml_por_unidade': 'Volume total, em mililitros, de uma unidade de tinta cheia.',
    'acabamento.pintura.uso_de_tinta_medio': 'Quantidade de tinta, em mililitros, usada na pintura desta peça.',
    'logistica.embrulho': 'Custo total do material usado para embalar a peça.',
    'logistica.descontos': 'Desconto da promoção, em reais. Ele reduz o custo antes do cálculo do lucro.',
    'logistica.impostos': 'Valor dos impostos e taxas relacionados à peça, em reais.',
    'logistica.frete': 'Custo do envio pelo correio ou do deslocamento de veículo para entregar a peça.',
    'mao_de_obra.ganho_por_hora': 'Quanto você cobra por hora trabalhada. Esse valor remunera seu tempo e entra no custo da peça. O lucro é calculado depois.',
    'mao_de_obra.horas_trabalhadas': 'Total de horas de trabalho que você investiu na produção desta peça.',
}

# Each entry identifies its fields, calculation and a worked example.
SECTIONS = [
    ('Material', 'material', 'Material = (peso ÷ 1.000) × preço do kg × (1 + suportes ÷ 100) + custo fixo',
     'Dividir por mil converte gramas em quilos. Para 100 g de resina a R$ 180/kg, a peça custa R$ 18. Com 20% extras de suportes e R$ 2 fixos, o material soma R$ 23,60.'),
    ('Gasto em energia', 'energia', 'Energia = impressão + lixa/retificadora + lavagem/cura + pintura',
     'Cada campo recebe um valor em reais. Se a impressora gastou R$ 3 e a cura R$ 0,50, o subtotal é R$ 3,50. Use a calculadora de consumo para transformar potência e tempo em custo.'),
    ('Desgaste', 'desgaste', 'LCD = (preço LCD ÷ vida útil em horas) × tempo total<br>FEP = (preço FEP ÷ durabilidade) × (área ÷ 100 + 0,33)<br>Desgaste = LCD + FEP + manutenção extra',
     'A tela é rateada pelas horas de impressão. Para o FEP, o programa distribui o preço pelas impressões e aplica um fator de área com uma parcela fixa de 0,33. É uma estimativa do programa. Uma tela de R$ 600 que dura 2.000 h custa R$ 1,50 em 5 h. Um FEP de R$ 100 para 100 impressões, usando 50% da área, acrescenta R$ 0,83. Preencha os dois divisores: se um deles for zero, todo o subtotal de desgaste fica em zero.'),
    ('Acabamento · Lavagem', 'acabamento.lavagem', 'Lavagem = (preço do litro ÷ lavagens por litro) × litros usados',
     'O solvente pode atender várias lavagens. Um litro de R$ 30 que rende 10 lavagens representa R$ 3 por lavagem de 1 L, ou R$ 1,50 quando se usa meio litro.'),
    ('Acabamento · Lixa', 'acabamento.lixa', 'Lixa = (custo da ponta ÷ vida útil em usos) × pontas usadas',
     'A peça recebe a fração de desgaste das ferramentas usadas nela. Duas pontas de R$ 8, com vida útil de 20 usos cada, acrescentam R$ 0,80.'),
    ('Acabamento · Pintura', 'acabamento.pintura', 'Pintura = (custo da unidade × ml usados) ÷ ml por unidade',
     'O volume usado determina a fração do frasco consumida. Se o frasco de 60 ml custa R$ 15, usar 4 ml custa R$ 1.'),
    ('Despesas', None, 'Valor da linha = quantidade × valor unitário<br>Despesas = soma dos valores das linhas',
     'Em Adicionar, informe o nome do item, o tipo para identificá-lo, a quantidade e o preço de uma unidade. Duas luvas de R$ 1,50 aparecem na tabela como R$ 3. Cada linha é arredondada para centavos antes da soma. Use esta etapa para consumíveis que ainda não entraram em outro bloco.'),
    ('Logística', 'logistica', 'Logística = embrulho + impostos + frete − valor absoluto do desconto',
     'Some os custos de entrega e desconte a promoção uma vez. Embalagem de R$ 3, taxas de R$ 1, frete de R$ 10 e desconto de R$ 2 somam R$ 12. Mesmo digitado com sinal negativo, o desconto é subtraído. A logística pode ficar negativa.'),
    ('Mão de obra', 'mao_de_obra', 'Mão de obra = ganho por hora × horas trabalhadas',
     'Informe seu tempo de trabalho na peça, incluindo tarefas como montagem ou acabamento. Três horas a R$ 15/h acrescentam R$ 45 ao custo. O tempo da máquina entra separadamente nos cálculos de energia e desgaste.'),
    ('Total e lucro', None, 'Total gasto = soma dos subtotais<br>Lucro = total gasto × percentual ÷ 100<br>Preço final = total gasto + lucro',
     'O controle Lucro estimado acrescenta de 0% a 100% sobre o custo. Com R$ 80 de custo e 25%, o lucro é R$ 20 e o preço é R$ 100. A sugestão classifica o percentual: até 10% é Baixo, até 30% Ideal, até 60% Alto e acima disso Muito Alto. O custo tem piso zero. O teto do preço é R$ 9.999.999.999,00; ao atingi-lo, o lucro fica limitado ao espaço restante. No gráfico, cada cor representa uma parcela positiva do orçamento.'),
    ('Calculadora de consumo', None, 'Horas por dia = minutos por dia ÷ 60<br>kWh por dia = potência (W) × horas por dia ÷ 1.000<br>kWh por mês = kWh por dia × dias de uso<br>Custo do período = kWh do período × tarifa por kWh',
     'Informe a potência do aparelho, os minutos de uso por dia, os dias de uso no mês e o preço local do kWh. Um aparelho de 200 W ligado por 120 minutos consome 0,4 kWh por dia. A R$ 1/kWh, são R$ 0,40 por dia ou R$ 12 em 30 dias. Ao aplicar no orçamento, escolha o equipamento e o período correspondente à peça.'),
    ('Conversor de moedas', None, 'Valor convertido = preço final em reais × unidades da moeda por real',
     'A ferramenta consulta as cotações ao abrir. Para uma moeda manual, informe o nome ou sigla e quantas unidades valem R$ 1. Com uma taxa de 0,20, um orçamento de R$ 100 equivale a 20 unidades. A conversão serve para consulta e mantém o orçamento em reais.'),
    ('Preenchimento e arquivos', None, '', 'Projeto, cliente e observações identificam a proposta. Use Importar para abrir um projeto JSON ou CSV. Em Exportar, escolha projeto editável para guardar todos os campos, resumo CSV para conferir custos ou PDF para enviar a proposta. Nos campos decimais, use ponto ou vírgula sem separadores de milhar. Na área do FEP, use ponto para frações; vazia ou inválida, a área vale 100%. No desgaste, os campos de horas e durabilidade aceitam inteiros e assumem zero quando vazios ou inválidos. No acabamento, as contagens e os mililitros aceitam inteiros e assumem 1 quando vazios ou inválidos. Divisores zero no acabamento também são tratados como 1. Os demais campos numéricos vazios valem zero.'),
]


def section_html(index):
    title, prefix, formula, explanation = SECTIONS[index]
    fields = ''.join(f'<p><b>{escape(tr(label))}</b><br>{escape(tr(FIELD_TIPS[path]))}</p>'
                     for path, label, _ in FIELDS if prefix and path.startswith(prefix + '.'))
    calculation = f'<h3>{tr("Cálculo")}</h3><p style="color:#80e6ce">{tr(formula)}</p>' if formula else ''
    return f'<h2>{escape(tr(title))}</h2>{fields}{calculation}<p>{escape(tr(explanation))}</p>'
