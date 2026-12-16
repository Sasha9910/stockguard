# Gestão de Inventário — Supermercado

Projeto de avaliação da unidade curricular **Linguagens de Programação**
Licenciatura em Engenharia Informática — Instituto Politécnico de Beja
Ano letivo 2026/2027 — Docente: Prof. Pedro Moreira

## Autores

| Nome | Número | Email |
|---|---|---|
| Alejandro Hernández Hernández | 27659 | _27659@stu.ipbeja.pt_ |
| Faque Momade                  | 27626 | _27626@stu.ipbeja.pt_ |

## Descrição do problema

Num supermercado, os produtos existem em dois locais: no **armazém** e na **loja** (expostos para venda). É necessário saber, a cada momento, quanto existe em cada local, quando é preciso repor e que produtos estão próximos do fim da validade.

Além disso, o mesmo produto chega em **lotes** diferentes, cada um com a sua quantidade e data de validade, e alguns produtos são vendidos **à unidade** enquanto outros são vendidos **ao peso**.

## Descrição da solução

Aplicação de linha de comandos em Python que permite:

- Registar, consultar, atualizar e remover produtos;
- Registar a entrada de mercadoria no armazém, por lote;
- Repor a loja a partir do armazém;
- Registar vendas;
- Emitir alertas quando o stock do armazém ou da loja atinge o mínimo definido;
- Identificar lotes próximos do fim da validade (base para a aplicação de descontos);
- Pesquisar produtos por nome, filtrar por categoria e ordenar por nome, preço ou quantidade;
- Obter um resumo por categoria (número de produtos e valor em stock);
- Guardar automaticamente os dados em JSON e importar/exportar produtos em CSV.

## Instalação e execução

Requisitos: **Python 3.10 ou superior**. Não são necessárias bibliotecas externas.

```bash
git clone https://10.10.0.1/27659/stockguard.git   # requer a VPN WireGuard do docente
cd stockguard
python -m venv .venv                # opcional
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt     # não instala nada, só documenta as dependências
python main.py
```

Na primeira execução é criado o ficheiro `data/inventory.json` com três produtos de exemplo. Daí em diante, cada operação que altera dados guarda-os automaticamente. Para recomeçar com os dados de exemplo, apague `data/inventory.json`.

## Dependências

Apenas a **biblioteca-padrão** do Python (`datetime`, `json`, `csv`, `os`, `tempfile`, `math`, `functools`, `collections`, `unittest`). Não é usado código, conjuntos de dados ou serviços externos.

## Exemplos de utilização

Registar uma venda (opção 8) e tentar vender mais do que existe:

```
Opção: 8
Código do produto: p001
Quantidade vendida (un): 5
Venda registada: 5 un de Iogurte Natural = 2.25 €

Opção: 8
Código do produto: P001
Quantidade vendida (un): 999
Erro: Stock insuficiente na loja (25 un).
```

Exportar e importar produtos em CSV (opções 11 e 12). O CSV tem as colunas
`code,name,category,unit,price,warehouse_min,store_min,warehouse_location,store_location`
(a exportação acrescenta `warehouse_qty` e `store_qty`). Na importação, as linhas inválidas são ignoradas e listadas:

```
Opção: 12
Ficheiro CSV de origem: novos.csv
1 produto(s) importado(s).
  Ignorado — Linha 3: A unidade tem de ser 'un' ou 'kg'.
```

## Organização dos módulos

```
main.py                  interface de texto (menus, leitura e validação de input)
inventory/
    exceptions.py        exceções próprias (ValidationError, StorageError, ...)
    validation.py        validadores reutilizáveis (texto e números)
    batch.py             classe Batch: lote com quantidade e validade
    product.py           classe Product: stock em armazém/loja, FEFO, vendas
    stock.py             classe Inventory: coleção, pesquisa, ordenação, relatórios
    storage.py           persistência em JSON e importação/exportação CSV
    sample.py            dados de exemplo da primeira execução
tests/                   testes automatizados (unittest)
data/inventory.json      dados guardados (criado automaticamente, ignorado pelo Git)
```

### Decisões de desenho

- **Lotes com validade própria:** cada produto mantém uma lista de lotes no armazém e outra na loja. As quantidades totais são calculadas a partir dos lotes, evitando dados inconsistentes.
- **Regra FEFO (*First Expired, First Out*):** na reposição e na venda, é sempre retirado primeiro o lote que expira mais cedo, tal como num supermercado real.
- **Unidade de medida única por produto:** o campo `unit` (`"un"` ou `"kg"`) indica como o produto é medido. Os produtos à unidade só aceitam quantidades inteiras.
- **Estruturas de dados:**
  - **Classes** (`Product`, `Batch`, `Inventory`) para agrupar dados e comportamento;
  - **Dicionário** em `Inventory` (código → produto) para pesquisas por código em tempo constante; dicionário de funções (`SORT_KEYS`) para os critérios de ordenação; dicionários aninhados no resumo por categoria;
  - **Conjuntos** para obter as categorias distintas;
  - **Listas** para coleções que mudam (lotes); **tuplos** para valores fixos e registos que não devem ser alterados (unidades válidas, lotes retirados, pares produto/lote a expirar).
- **Programação funcional:** `filter` e *lambdas* na pesquisa e filtragem (`Inventory.select` recebe uma função como argumento), `sorted` com funções de chave e `functools.reduce` no cálculo do valor em stock.
- **Tratamento de erros:** o domínio levanta exceções próprias (`InventoryError` e subclasses) com mensagens em português; a interface apanha-as num único ponto e mostra o erro sem terminar o programa. Os ficheiros inválidos ou em falta levantam `StorageError`.
- **Persistência segura:** o JSON é escrito primeiro para um ficheiro temporário e só depois substitui o original; um ficheiro de dados corrompido nunca é sobrescrito com os dados de exemplo.
- **Idioma:** o código (identificadores, comentários e *docstrings*) está em inglês; os textos apresentados ao utilizador estão em português.

## Testes

```bash
python -m unittest -v
```

Os testes estão em `tests/` e cobrem validação de dados, regra FEFO, vendas e reposição, alertas, pesquisa/ordenação, relatórios e persistência (JSON e CSV, com ficheiros temporários).

## Limitações conhecidas

- Interface apenas em linha de comandos; um só utilizador de cada vez (não há controlo de acesso concorrente ao ficheiro JSON).
- A regra de desconto para lotes a menos de 3 dias da validade ainda não está aplicada ao preço: os lotes são apenas identificados nos alertas.
- Não há histórico de vendas nem de movimentos.
- Lotes expirados no armazém ou na loja não são removidos automaticamente.
- A importação CSV cria produtos sem stock e rejeita códigos já existentes (não atualiza).
