
# 🍀 Mega Sena Statistical Analyzer

Análise estatística de mais de **3000 concursos da Mega-Sena** utilizando **Python**, **SQLite** e técnicas de exploração de dados.

O projeto foi desenvolvido com o objetivo de estudar conceitos de:

- 📊 Estatística
- 📈 Análise de Dados
- 🗄️ Banco de Dados
- 🐍 Python
- ⚡ Processamento de informações
- 📉 Visualização de métricas

> **Objetivo:** explorar padrões históricos e desenvolver algoritmos de análise.
>
> **Importante:** o projeto **não possui a finalidade de prever resultados futuros**, uma vez que a Mega-Sena é baseada em sorteios aleatórios e cada combinação possui a mesma probabilidade matemática.

---

# Dashboard

## Visão Geral

![visao_geral](assets/images/visao_geral.png)

## Frequências

![frequencias](assets/images/frequencias.png)

## Tendências

![Tendencias](assets/images/Tendencias.png)

## Duplas e Trios

![Duplas_trios](assets/images/Duplas_trios.png)

---

# Tecnologias utilizadas

- Python
- SQLite
- Requests
- JSON
- HTML
- CSS
- JavaScript

---

# Principais funcionalidades

- ✅ Extração automática dos concursos pela API
- ✅ Armazenamento em banco SQLite
- ✅ Dashboard visual
- ✅ Análise estatística
- ✅ Exportação para JSON
- ✅ Exportação para CSV
- ✅ Consulta por intervalo de concursos
- ✅ Atualização incremental do banco

---

# Estrutura do projeto

| Arquivo | Função |
|---|---|
| `megasena_extractor.py` | Extrai dados da API Caixa para o banco SQLite |
| `megasena_analysis.py` | Executa análises estatísticas e gera relatório |
| `megasena_dashboard.html` | Dashboard visual interativo |
| `megasena_export_json.py` | Exporta os dados do SQLite para JSON |

---

# Fluxo da aplicação

```text
API Caixa
      │
      ▼
megasena_extractor.py
      │
      ▼
 SQLite (megasena.db)
      │
      ├────────► megasena_analysis.py
      │                 │
      │                 ├── Relatório
      │                 └── CSV
      │
      └────────► megasena_export_json.py
                        │
                        ▼
                  sorteios.json
                        │
                        ▼
            megasena_dashboard.html
```

---

# Instalação

## Instalar dependências

```bash
pip install requests
```

---

# Extração dos dados

## Primeira execução

```bash
python megasena_extractor.py
```

O sistema irá:

- Consultar o último concurso disponível na API
- Baixar todos os aproximadamente 3000+ concursos
- Criar automaticamente o banco `megasena.db`

Tempo médio:

- aproximadamente 25–40 minutos
- delay padrão de 0.3 segundos entre requisições

---

## Extrair apenas um intervalo

```bash
python megasena_extractor.py --inicio 2900 --fim 3016
```

---

## Atualizar apenas novos concursos

```bash
python megasena_extractor.py --update
```

---

# Gerando análises

```bash
python megasena_analysis.py
```

## Analisar apenas os últimos concursos

```bash
python megasena_analysis.py --ultimos 500
```

## Exportar CSV

```bash
python megasena_analysis.py --export
```

Arquivos gerados:

- `megasena_freq_numeros.csv`
- `megasena_duplas.csv`
- `megasena_tendencias.csv`

---

# Dashboard

Abra no navegador:

```text
megasena_dashboard.html
```

Para utilizar dados reais:

1. Execute:

```bash
python megasena_export_json.py
```

2. Será gerado:

```text
sorteios.json
```

3. Importe o arquivo no Dashboard.

---

# Estrutura do banco

## Tabela `sorteios`

| Campo | Tipo | Descrição |
|---|---|---|
| concurso | INTEGER | Número do concurso (PK) |
| data | TEXT | Data do sorteio |
| dezenas | TEXT | JSON array ordenado |
| d1–d6 | INTEGER | Dezenas indexadas para consultas rápidas |
| ganhadores_6/5/4 | INTEGER | Quantidade de ganhadores |
| premio_6/5/4 | REAL | Valor do prêmio |
| acumulado | INTEGER | Indica se acumulou |
| acumulado_val | REAL | Valor acumulado |
| raw_json | TEXT | Resposta completa da API |

---

# Análises disponíveis

| Análise | Descrição |
|---|---|
| Frequência por número | Quantas vezes cada número foi sorteado |
| Duplas mais frequentes | Top pares mais recorrentes |
| Trios mais frequentes | Top trios |
| Paridade | Distribuição entre pares e ímpares |
| Consecutivos | Quantidade de números consecutivos por concurso |
| Soma das dezenas | Distribuição e média das somas |
| Atraso | Números há mais concursos sem aparecer |
| Tendência recente | Comparação entre últimos 100 concursos e histórico |

---

# Exemplos de consultas SQL

## Sorteios contendo o número 10

```sql
SELECT concurso, data, dezenas
FROM sorteios
WHERE d1=10
OR d2=10
OR d3=10
OR d4=10
OR d5=10
OR d6=10;
```

## Quantidade de concursos acumulados

```sql
SELECT COUNT(*)
FROM sorteios
WHERE acumulado=1;
```

## Últimos 10 concursos

```sql
SELECT concurso, data, dezenas
FROM sorteios
ORDER BY concurso DESC
LIMIT 10;
```

---

# Próximas melhorias

- [ ] Sistema de pontuação para combinações
- [ ] Dashboard com filtros avançados
- [ ] API REST para consultas
- [ ] Geração automática de gráficos
- [ ] Testes automatizados
- [ ] Dockerização do projeto
- [ ] Pipeline de atualização automática
- [ ] Estudos utilizando técnicas de Machine Learning para exploração dos dados

---

# Aviso

Este projeto tem finalidade **educacional e de estudo**.

As análises apresentadas exploram padrões históricos dos concursos e servem para demonstrar conceitos de estatística, análise de dados e desenvolvimento de software.

A ocorrência de determinados padrões no passado **não implica capacidade de prever resultados futuros**, pois, em um sorteio aleatório, todas as combinações possuem a mesma probabilidade matemática.
