# Maker Price 3D — Qt com cálculos originais

Esta preview preserva os 30 campos numéricos, a tabela de despesas, o controle de lucro e as fórmulas da edição Tkinter. A disposição mantém Material/Energia/Desgaste à esquerda, Acabamento/Despesas no centro e Logística/Mão de obra/Total à direita, com cores por etapa.

## Windows

Extraia todo o ZIP e abra `MakerPrice3D-Studio.exe`. Mantenha a pasta `_internal` junto ao executável. Não precisa instalar Python. A compilação Windows executa os testes e verifica a inicialização do executável e a exportação PDF.

## Campos e regras preservados

- Material: resina, suportes, peso e custo fixo.
- Energia: impressão, lixa/retificadora, lavagem/cura e pintura.
- Desgaste: preço LCD, vida útil, tempo total, preço FEP, durabilidade, área e manutenção extra.
- Acabamento: os três campos individuais de lavagem, lixa e pintura.
- Despesas: nome, tipo, quantidade e valor total da linha, arredondado como no original.
- Logística: embrulho, descontos, impostos e frete. Desconto reduz o custo antes do lucro.
- Mão de obra: ganho por hora e horas trabalhadas.
- Lucro: acréscimo de 0 a 100% sobre o custo, com as mesmas sugestões.

Também são preservados os valores padrão para campos vazios, as regras para divisão por zero, o fator de 0,33 no desgaste do FEP e os limites de R$ 9.999,99. Um aviso aparece quando o limite é atingido. Os testes comparam as fórmulas Qt diretamente com funções do código original, incluindo 200 cenários variados. Valores não finitos e arquivos inválidos são rejeitados.

## Funcionalidades adicionais

Biblioteca local com busca e duplicação, perfis reutilizáveis, observações, proposta PDF, custos CSV, JSON compatível com a edição original, calculadora de energia e conversor de moedas com consulta assíncrona. O conversor consulta exchangerate-api.com somente ao abrir; moedas ausentes no serviço ficam sem cotação.

`Salvar` (Ctrl+S) salva na biblioteca. `Exportar → Orçamento JSON` cria um arquivo externo. JSON antigos abrem diretamente; o JSON exportado mantém os campos antigos e acrescenta metadados opcionais `_studio`.

O banco desta edição é `original-qt.sqlite3` na pasta de dados Qt do aplicativo (AppData no Windows). Faça backup com o programa fechado. Os orçamentos da preview de lotes v2 continuam no banco separado `studio.sqlite3`, acessível por **Ferramentas → Studio de lotes anterior**. Os cálculos dessa janela anterior são diferentes e não são convertidos automaticamente.

## Executar e testar

```bash
python -m pip install -r requirements-qt.txt
python main_qt.py
python -m unittest discover -s tests -v
python main_qt.py --smoke-test
```

Para gerar EXE, execute no Windows:

```bash
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --windowed --onedir --name MakerPrice3D-Studio --icon assets/favicon.ico --add-data "LICENSE.txt;." main_qt.py
```

Código original: `main.py`. Nova entrada: `main_qt.py`. Fórmulas compatíveis: `makerprice/classic.py`; interface: `classic_ui.py`; ferramentas auxiliares: `classic_tools.py`. GPL v3 ou posterior, conforme a licença do projeto. Qt/PySide6 mantêm suas respectivas licenças.
