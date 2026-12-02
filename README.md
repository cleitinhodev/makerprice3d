# Maker Price 3D

Calculadora de orçamentos para impressão 3D em **resina**. Reúna o consumo de material, o desgaste da impressora, o acabamento e o seu tempo de trabalho para descobrir quanto a peça custa e definir por quanto vendê-la. O painel recalcula o orçamento conforme você preenche os campos.

**[Baixar a versão 2.1.0 para Windows 64 bits](https://github.com/cleitinhodev/makerprice3d/releases/download/v2.1.0/MakerPrice3D-v2.1.0-Windows-x64.zip)** · [Notas da versão](https://github.com/cleitinhodev/makerprice3d/releases/tag/v2.1.0)

Extraia **todo o ZIP** e abra `MakerPrice3D-Studio.exe` na pasta extraída. O pacote inclui o Python e o Qt.

![Painel da versão 2.0.2 com os custos de uma miniatura em resina, lucro de 30% e preço final de R$ 95,30](docs/imagens/2.0.2/orcamento.png)

## Idioma do programa

Na primeira abertura, o Maker Price 3D usa o idioma de exibição do sistema. Estão disponíveis português, inglês, espanhol, alemão, francês, chinês simplificado e japonês. Para outros idiomas, o programa abre em inglês.

Use o seletor no topo para mudar de idioma durante a edição ou escolha **Sistema** para voltar à detecção automática. A escolha fica salva no computador. A interface, as dicas, o guia F1, a ordem de projeto em PDF e o resumo de custos em CSV acompanham o idioma. Os cálculos continuam em reais (R$), e os projetos editáveis em JSON e CSV podem ser reabertos em qualquer idioma.

## Fazer o primeiro orçamento

1. Em **Novo**, dê um nome ao projeto. Em **Material**, informe o preço de 1 kg de resina e o peso da peça. Se o peso do fatiador já inclui os suportes, use **0%** em Suportes.
2. Preencha as etapas usadas na produção. Em **Desgaste**, registre o tempo de impressão. Em **Mão de obra**, registre as horas que você trabalhou. Uma peça pode passar cinco horas na impressora e exigir apenas meia hora de trabalho manual.
3. Ajuste **Lucro estimado**. A barra colorida mostra quanto cada parcela positiva representa no orçamento, incluindo o lucro. Uma parcela negativa, como um desconto líquido na logística, afeta o preço e fica fora da barra.
4. Use **Exportar → Projeto editável** para guardar os dados em JSON ou CSV. **Importar** reabre esses projetos e aceita JSON da edição original. Em **Exportar → Ordem de projeto (PDF)**, gere um documento A4 com projeto, cliente, campos preenchidos, despesas, custo, lucro e preço final. A última seção explica as fórmulas. [Ver uma ordem de exemplo](docs/exemplos/ordem-de-projeto.pdf). Para conferir os subtotais em uma planilha, escolha **Resumo de custos (CSV)**.

## Como cada etapa entra no preço

Os exemplos da tabela usam o [orçamento da miniatura mostrado no painel](tests/fixtures/original_quote.json). Você pode importar esse JSON e conferir cada etapa.

| Etapa | Fórmula | Por que entra assim |
|---|---|---|
| **Material** | `(peso em g ÷ 1.000) × preço do kg × (1 + suportes % ÷ 100) + custo fixo` | Converte o peso em kg e cobra a fração de resina consumida. Os suportes acrescentam material proporcional ao peso. O custo fixo é somado uma vez. No exemplo, 151 g a R$ 180/kg, 15% de suportes e R$ 2 fixos dão **R$ 33,26**. |
| **Energia** | `impressão + lixa/retificadora + lavagem/cura + pintura` | Cada campo recebe o **custo em reais** do equipamento usado na peça. R$ 1,20 + R$ 0,10 + R$ 0,30 + R$ 0,15 dão **R$ 1,75**. A calculadora de consumo, abaixo, transforma watts e tempo em reais. |
| **Desgaste do LCD** | `(preço da tela ÷ vida útil em horas) × horas de impressão` | Distribui a reposição da tela pelas horas de uso. Uma tela de R$ 600 com vida útil estimada de 2.000 h consome **R$ 1,50** dessa reserva em 5 h. |
| **Desgaste do FEP** | `(preço do filme ÷ durabilidade em impressões) × (área % ÷ 100 + 0,33)` | Rateia o preço do filme pelas impressões e pondera o resultado pela área usada. **0,33 é uma parcela fixa da estimativa do programa.** Um filme de R$ 60 para 100 impressões, com 50% de área, contribui com R$ 0,498. |
| **Desgaste total** | `desgaste LCD + desgaste FEP + manutenção extra` | Reúne as duas reservas de reposição e uma parcela opcional de manutenção. No exemplo, R$ 1,50 + R$ 0,498 + R$ 1 aparecem como **R$ 3,00**. Se a vida útil do LCD **ou** a durabilidade do FEP for zero, o programa zera **todo este bloco**, inclusive a manutenção extra. |
| **Lavagem** | `(preço de 1 L de solvente ÷ lavagens por litro) × litros usados` | Distribui o custo do solvente por suas reutilizações. Um litro de R$ 25 que rende 20 lavagens acrescenta **R$ 1,25** ao usar 1 L. |
| **Lixa** | `(preço da ponteira ÷ vida útil em usos) × pontas usadas` | Cobra a fração de vida útil das ferramentas usadas na peça. Duas pontas de R$ 8, com 20 usos cada, acrescentam **R$ 0,80**. |
| **Pintura** | `preço do frasco × ml usados ÷ ml do frasco cheio` | Cobra a fração de tinta consumida. Usar 5 ml de um frasco de 60 ml que custa R$ 15 acrescenta **R$ 1,25**. |
| **Despesas** | `valor da linha = quantidade × preço unitário`; o subtotal soma as linhas | Inclui itens como luvas e filtros. Cada linha guarda o **total já arredondado para centavos**. Duas luvas a R$ 3 e um filtro a R$ 1,50 somam **R$ 7,50**. |
| **Logística** | `embrulho + impostos + frete − valor absoluto do desconto` | Soma os custos de entrega e aplica a promoção antes do lucro. R$ 3 de embalagem + R$ 1 de taxas + R$ 10 de frete − R$ 2 de desconto dão **R$ 12,00**. O desconto é subtraído mesmo quando digitado com sinal negativo. |
| **Mão de obra** | `ganho por hora × horas trabalhadas` | Remunera o tempo de quem produz a peça. Meia hora a R$ 25/h acrescenta **R$ 12,50** ao custo. O percentual de lucro é aplicado na etapa seguinte. |

### Total, lucro e arredondamento

- **Total gasto** soma Material, Energia, Desgaste total, Lavagem, Lixa, Pintura, Despesas, Logística e Mão de obra. A logística pode ser negativa. O total gasto tem piso de R$ 0,00.
- **Lucro** é `total gasto × percentual ÷ 100`. **Preço final** é `total gasto + lucro`. Com custo de R$ 80 e acréscimo de 25%, você ganha R$ 20 e o preço chega a R$ 100. Nesse exemplo, o lucro representa 20% do preço de venda.
- **Sugestão** identifica a faixa escolhida no controle de 0 a 100%: *Baixo* até 10%, *Ideal* de 11 a 30%, *Alto* de 31 a 60% e *Muito Alto* de 61 a 100%. São faixas fixas do aplicativo.
- **Centavos** são exibidos com duas casas. Com exceção das linhas de despesas, os cálculos usam a precisão interna antes de formatar a tela. Por isso, somar os números já exibidos pode produzir uma diferença de um centavo. No exemplo da miniatura, o preço com 30% de lucro é **R$ 95,30**.
- **Teto** de R$ 9.999.999.999,00 para o custo e o preço final. Material, Energia, Desgaste, cada etapa de Acabamento e Mão de obra são limitados entre zero e esse teto. A Logística admite também o limite negativo. Se o acréscimo ultrapassaria o teto da venda, o lucro fica limitado à diferença entre o teto e o total gasto.

### Calculadora de consumo

Abra **Calculadora de consumo kWh** no bloco Energia. Informe a potência em watts, minutos de uso por dia, dias de uso no mês e tarifa em R$/kWh. A conta converte minutos em horas e watts em quilowatts para aplicar a unidade cobrada na conta de luz.

| Resultado | Cálculo |
|---|---|
| Consumo diário em kWh | `potência (W) × (minutos por dia ÷ 60) ÷ 1.000` |
| Consumo mensal em kWh | `consumo diário × dias de uso no mês` |
| Custo diário ou mensal em R$ | `consumo em kWh do período × tarifa por kWh` |

Um aparelho de **200 W**, ligado por **120 minutos por dia**, consome **0,4 kWh por dia**. A R$ 1,00/kWh, o custo é **R$ 0,40 por dia** ou **R$ 12,00 em 30 dias**. Ao aplicar o resultado, escolha a etapa e o período correspondentes à peça.

![Calculadora de consumo preenchida com 200 W, 120 minutos por dia, 30 dias e tarifa de R$ 1,00 por kWh](docs/imagens/2.0.2/energia.png)

### Conversor de moedas

Em **Ferramentas → Conversor de moedas**, a conta é `preço final em reais × unidades da moeda por R$ 1`. Por exemplo, com taxa de 0,20, R$ 100 equivalem a 20 unidades. O conversor consulta cotações online ao abrir. Também aceita taxas manuais que ficam salvas no computador. A conversão é uma consulta: a proposta continua em reais.

## Regras de preenchimento

- Nos campos decimais, use ponto ou vírgula **sem separador de milhar**. Digite `2000` para duas mil horas. Em **Área (%) do FEP**, use ponto para frações, como `12.5`. Área vazia ou inválida assume **100%**.
- **Vida útil do LCD, tempo total de impressão e durabilidade do FEP** usam inteiros. Valores vazios ou inválidos nesses campos equivalem a zero. **Horas trabalhadas** admite frações, como `0,5`.
- No **Acabamento**, lavagens por litro, vida útil e quantidade de pontas, volume do frasco e ml de tinta usados são inteiros. Quando vazios ou inválidos, esses campos assumem **1**. Divisores zero também são tratados como 1. Os campos decimais de preço e litros vazios ou com texto inválido equivalem a zero.
- Na inclusão de uma **despesa**, quantidade e preço unitário são usados em valor absoluto. Quantidade vazia ou inválida assume 1. Preço vazio ou inválido assume zero.

## Biblioteca, perfis e ajuda

Use **Biblioteca** para guardar, buscar, abrir e duplicar orçamentos no computador. Use **Perfis** para reaplicar os valores que se repetem entre projetos, como o preço da resina ou os parâmetros de desgaste. Passe o mouse sobre um campo para ler sua descrição, ou pressione **F1** para consultar as fórmulas e exemplos enquanto edita.

![Janela Ajuda da versão 2.0.2 aberta no tópico Desgaste, com os campos do LCD e do FEP](docs/imagens/2.0.2/ajuda.png)

## Executar pelo código-fonte

Com Python 3.12, instale as dependências e inicie a interface Qt:

```bash
python -m pip install -r requirements-qt.txt
python main.py
```

A implementação das fórmulas está em [makerprice/classic.py](makerprice/classic.py). Para executar os testes, use `python -m unittest discover -s tests -v`. Consulte também a [licença do projeto](LICENSE.txt).
