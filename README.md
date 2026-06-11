# 🍀 Mega Sena — Sistema de Análise de Padrões

## Arquivos

| Arquivo | Função |
|---|---|
| `megasena_extractor.py` | Extrai dados da API Caixa → banco SQLite |
| `megasena_analysis.py` | Análise estatística + relatório no terminal |
| `megasena_dashboard.html` | Dashboard visual interativo |
| `megasena_export_json.py` | Extrai dados do SQLite como Json |

---

## 1. Instalar dependências

```bash
pip install requests
```

---

## 2. Extrair todos os sorteios (primeira vez)

```bash
python megasena_extractor.py
```

Isso vai:
- Consultar o último concurso disponível na API
- Baixar todos os ~3000+ sorteios (leva ~25–40 min com delay de 0.3s)
- Criar o arquivo `megasena.db` (SQLite)

Para apenas um intervalo:
```bash
python megasena_extractor.py --inicio 2900 --fim 3016
```

Para atualizar (novos concursos):
```bash
python megasena_extractor.py --update
```

---

## 3. Gerar relatório no terminal

```bash
python megasena_analysis.py
```

Análise dos últimos 500 sorteios:
```bash
python megasena_analysis.py --ultimos 500
```

Exportar CSVs:
```bash
python megasena_analysis.py --export
```

Gera:
- `megasena_freq_numeros.csv`
- `megasena_duplas.csv`
- `megasena_tendencias.csv`

---

## 4. Dashboard visual

Abra `megasena_dashboard.html` no navegador.

Para usar com dados reais, exporte um JSON do banco utilizando o script `megasena_export_json`.

Depois importe o `sorteios.json` no dashboard.

---

## Estrutura do banco (megasena.db)

### Tabela `sorteios`
| Campo | Tipo | Descrição |
|---|---|---|
| concurso | INTEGER | Número do concurso (PK) |
| data | TEXT | Data do sorteio |
| dezenas | TEXT | JSON array ordenado |
| d1–d6 | INTEGER | Dezenas indexadas (para queries rápidas) |
| ganhadores_6/5/4 | INTEGER | Número de ganhadores por faixa |
| premio_6/5/4 | REAL | Valor do prêmio por faixa |
| acumulado | INTEGER | 1 se acumulou |
| acumulado_val | REAL | Valor acumulado |
| raw_json | TEXT | Resposta completa da API |

---

## Análises disponíveis

| Análise | Descrição |
|---|---|
| Frequência por número | Quantas vezes cada número (1–60) foi sorteado |
| Duplas mais frequentes | Top 30 pares que mais aparecem juntos |
| Trios mais frequentes | Top 15 trios |
| Paridade | Distribuição pares × ímpares (ex: 3P/3I mais comum) |
| Consecutivos | Quantos sorteios têm N números seguidos |
| Soma das dezenas | Distribuição e média da soma das 6 dezenas |
| Atraso | Números que estão há mais sorteios sem aparecer |
| Tendência recente | Últimos 100 vs histórico (em alta / em baixa) |

---

## Queries úteis no banco

```sql
-- Sorteios com o número 10
SELECT concurso, data, dezenas FROM sorteios
WHERE d1=10 OR d2=10 OR d3=10 OR d4=10 OR d5=10 OR d6=10;

-- Concursos acumulados
SELECT COUNT(*) FROM sorteios WHERE acumulado=1;

-- Últimos 10 sorteios
SELECT concurso, data, dezenas FROM sorteios ORDER BY concurso DESC LIMIT 10;
```

---

## ⚠️ Aviso

Análise estatística de loteria é para fins educacionais e de estudo de probabilidade.
A Mega Sena usa sorteio físico aleatório — nenhum padrão passado garante resultados futuros.
