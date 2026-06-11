"""
Mega Sena - Módulo de Análise e Padrões
Calcula frequências, duplas, padrões e gera insights.

Uso:
    python megasena_analysis.py
    python megasena_analysis.py --ultimos 500   # apenas últimos N sorteios
    python megasena_analysis.py --export        # exporta CSV com análises
"""

import sqlite3
import json
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from datetime import datetime
from statistics import median, mode, multimode

DB_PATH = "megasena.db"


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def load_sorteios(conn, limite=None):
    """Carrega sorteios do banco. Retorna lista de listas de dezenas."""
    query = "SELECT concurso, data, dezenas FROM sorteios ORDER BY concurso"
    if limite:
        query = f"SELECT concurso, data, dezenas FROM sorteios ORDER BY concurso DESC LIMIT {limite}"
    rows = conn.execute(query).fetchall()
    result = []
    for concurso, data, dezenas_json in rows:
        dezenas = json.loads(dezenas_json)
        result.append({"concurso": concurso, "data": data, "dezenas": dezenas})
    return result


# ──────────────────────────────────────────────
# FREQUÊNCIAS
# ──────────────────────────────────────────────

def freq_numeros(sorteios):
    """Frequência absoluta e relativa de cada número."""
    counter = Counter()
    for s in sorteios:
        counter.update(s["dezenas"])
    total = len(sorteios)
    result = []
    for num in range(1, 61):
        freq = counter.get(num, 0)
        result.append({
            "numero": num,
            "frequencia": freq,
            "percentual": round(freq / total * 100, 2) if total else 0,
        })
    return sorted(result, key=lambda x: -x["frequencia"])


def freq_duplas(sorteios, top=30):
    """Pares de números que mais saem juntos."""
    counter = Counter()
    for s in sorteios:
        for par in combinations(sorted(s["dezenas"]), 2):
            counter[par] += 1
    total = len(sorteios)
    result = []
    for (a, b), freq in counter.most_common(top):
        result.append({
            "dupla": f"{a:02d}-{b:02d}",
            "n1": a, "n2": b,
            "frequencia": freq,
            "percentual": round(freq / total * 100, 2),
        })
    return result


def freq_trios(sorteios, top=20):
    """Trios mais frequentes."""
    counter = Counter()
    for s in sorteios:
        for trio in combinations(sorted(s["dezenas"]), 3):
            counter[trio] += 1
    total = len(sorteios)
    result = []
    for trio, freq in counter.most_common(top):
        result.append({
            "trio": "-".join(f"{n:02d}" for n in trio),
            "frequencia": freq,
            "percentual": round(freq / total * 100, 2),
        })
    return result


# ──────────────────────────────────────────────
# PADRÕES
# ──────────────────────────────────────────────

def analise_paridade(sorteios):
    """Distribuição pares x ímpares por sorteio."""
    dist = Counter()
    for s in sorteios:
        pares = sum(1 for n in s["dezenas"] if n % 2 == 0)
        impares = 6 - pares
        dist[f"{pares}P/{impares}I"] += 1
    total = len(sorteios)
    return [
        {"combinacao": k, "ocorrencias": v, "percentual": round(v / total * 100, 2)}
        for k, v in sorted(dist.items(), key=lambda x: -x[1])
    ]


def analise_faixas(sorteios):
    """Quantos números caem em cada dezena (1-10, 11-20, ..., 51-60)."""
    faixas = ["01-10", "11-20", "21-30", "31-40", "41-50", "51-60"]
    contagem = defaultdict(Counter)
    for s in sorteios:
        cnt = Counter()
        for n in s["dezenas"]:
            faixa_idx = (n - 1) // 10
            cnt[faixas[faixa_idx]] += 1
        for faixa in faixas:
            contagem[faixa][cnt.get(faixa, 0)] += 1
    return dict(contagem)


def analise_soma(sorteios):
    """Distribuição da soma das 6 dezenas."""
    somas = [sum(s["dezenas"]) for s in sorteios]
    counter = Counter(somas)
    total = len(sorteios)

    # Agrupa em faixas de 20
    faixas = defaultdict(int)
    for soma, freq in counter.items():
        faixa = f"{(soma // 20) * 20 + 1}-{(soma // 20 + 1) * 20}"
        faixas[faixa] += freq

    return {
        "media":        round(sum(somas) / total, 1) if total else 0,
        "mediana":      median(somas),
        "moda":         multimode(somas),   # lista — pode haver empate
        "min":          min(somas),
        "max":          max(somas),
        "distribuicao": dict(sorted(faixas.items())),
    }


def analise_consecutivos(sorteios):
    """Quantos sorteios têm N números consecutivos."""
    def count_consec(nums):
        nums = sorted(nums)
        max_seq = 1
        cur = 1
        for i in range(1, len(nums)):
            if nums[i] == nums[i-1] + 1:
                cur += 1
                max_seq = max(max_seq, cur)
            else:
                cur = 1
        return max_seq

    counter = Counter()
    for s in sorteios:
        counter[count_consec(s["dezenas"])] += 1
    total = len(sorteios)
    return [
        {"max_consecutivos": k, "ocorrencias": v, "percentual": round(v / total * 100, 2)}
        for k, v in sorted(counter.items())
    ]


def atraso_numeros(sorteios):
    """Quantos sorteios cada número está sem aparecer (atraso)."""
    ultimo_sorteio = {n: 0 for n in range(1, 61)}
    sorteios_ord = sorted(sorteios, key=lambda x: x["concurso"])
    for i, s in enumerate(sorteios_ord, 1):
        for n in s["dezenas"]:
            ultimo_sorteio[n] = i
    total = len(sorteios_ord)
    result = []
    for num in range(1, 61):
        atraso = total - ultimo_sorteio[num]
        result.append({"numero": num, "atraso": atraso})
    return sorted(result, key=lambda x: -x["atraso"])


def tendencia_recente(sorteios, janela=100):
    """Frequência nos últimos N sorteios vs histórico geral."""
    if len(sorteios) < janela:
        janela = len(sorteios) // 2

    historico = Counter()
    recente = Counter()
    for s in sorteios:
        historico.update(s["dezenas"])

    sorteios_rec = sorted(sorteios, key=lambda x: x["concurso"])[-janela:]
    for s in sorteios_rec:
        recente.update(s["dezenas"])

    total_hist = len(sorteios)
    result = []
    for num in range(1, 61):
        freq_h = historico.get(num, 0) / total_hist * 100
        freq_r = recente.get(num, 0) / janela * 100
        tendencia = freq_r - freq_h
        result.append({
            "numero": num,
            "freq_historica_pct": round(freq_h, 2),
            "freq_recente_pct": round(freq_r, 2),
            "tendencia": round(tendencia, 2),  # positivo = em alta
        })
    return sorted(result, key=lambda x: -x["tendencia"])


# ──────────────────────────────────────────────
# REPORT
# ──────────────────────────────────────────────

def print_report(sorteios):
    total = len(sorteios)
    print(f"\n{'='*60}")
    print(f"  MEGA SENA - RELATÓRIO DE ANÁLISE")
    print(f"  {total} sorteios analisados")
    print(f"{'='*60}")

    # Top 10 números mais sorteados
    print("\n📊 TOP 10 NÚMEROS MAIS FREQUENTES:")
    for r in freq_numeros(sorteios)[:10]:
        bar = "█" * int(r["percentual"] * 2)
        print(f"  {r['numero']:02d}  {r['frequencia']:4d}x  ({r['percentual']:5.1f}%)  {bar}")

    # Top 10 números menos sorteados
    print("\n📉 TOP 10 NÚMEROS MENOS FREQUENTES:")
    for r in freq_numeros(sorteios)[-10:][::-1]:
        print(f"  {r['numero']:02d}  {r['frequencia']:4d}x  ({r['percentual']:5.1f}%)")

    # Top 10 duplas
    print("\n🔗 TOP 10 DUPLAS MAIS FREQUENTES:")
    for r in freq_duplas(sorteios, top=10):
        print(f"  {r['dupla']}  →  {r['frequencia']}x  ({r['percentual']}%)")

    # Top 5 trios
    print("\n🔺 TOP 5 TRIOS MAIS FREQUENTES:")
    for r in freq_trios(sorteios, top=5):
        print(f"  {r['trio']}  →  {r['frequencia']}x  ({r['percentual']}%)")

    # Paridade
    print("\n⚖️  DISTRIBUIÇÃO PARES/ÍMPARES:")
    for r in analise_paridade(sorteios)[:5]:
        print(f"  {r['combinacao']}  →  {r['ocorrencias']}x  ({r['percentual']}%)")

    # Soma
    soma = analise_soma(sorteios)
    print(f"\n➕ SOMA DAS DEZENAS: média={soma['media']}, mediana={soma['mediana']}, moda={soma['moda']}, min={soma['min']}, max={soma['max']}")

    # Consecutivos
    print("\n🔢 NÚMEROS CONSECUTIVOS:")
    for r in analise_consecutivos(sorteios):
        print(f"  Máx {r['max_consecutivos']} consecutivos  →  {r['ocorrencias']}x  ({r['percentual']}%)")

    # Atraso top 10
    print("\n⏳ TOP 10 NÚMEROS COM MAIOR ATRASO (sem aparecer):")
    for r in atraso_numeros(sorteios)[:10]:
        print(f"  {r['numero']:02d}  →  {r['atraso']} sorteios sem aparecer")

    # Tendência recente
    print("\n📈 TOP 10 NÚMEROS EM ALTA (últimos 100 sorteios vs histórico):")
    for r in tendencia_recente(sorteios)[:10]:
        sinal = "↑" if r["tendencia"] > 0 else "↓"
        print(f"  {r['numero']:02d}  {sinal} {abs(r['tendencia']):+.1f}%  (hist:{r['freq_historica_pct']}%  recente:{r['freq_recente_pct']}%)")

    print(f"\n{'='*60}\n")


def export_csv(sorteios):
    import csv

    # Frequências
    with open("megasena_freq_numeros.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["numero", "frequencia", "percentual"])
        w.writeheader()
        w.writerows(freq_numeros(sorteios))
    print("✓ megasena_freq_numeros.csv")

    # Duplas
    with open("megasena_duplas.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dupla", "n1", "n2", "frequencia", "percentual"])
        w.writeheader()
        w.writerows(freq_duplas(sorteios, top=100))
    print("✓ megasena_duplas.csv")

    # Tendências
    with open("megasena_tendencias.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["numero", "freq_historica_pct", "freq_recente_pct", "tendencia"])
        w.writeheader()
        w.writerows(tendencia_recente(sorteios))
    print("✓ megasena_tendencias.csv")

    print("\n✅ Exportação concluída!")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Análise Mega Sena")
    parser.add_argument("--ultimos", type=int, default=None, help="Analisar apenas últimos N sorteios")
    parser.add_argument("--export", action="store_true", help="Exportar CSVs")
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH)
    total_db = conn.execute("SELECT COUNT(*) FROM sorteios").fetchone()[0]

    if total_db == 0:
        print("⚠️  Banco vazio! Execute primeiro: python megasena_extractor.py")
        conn.close()
        exit(1)

    sorteios = load_sorteios(conn, limite=args.ultimos)
    conn.close()

    print_report(sorteios)

    if args.export:
        export_csv(sorteios)
