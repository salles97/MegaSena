"""
Mega Sena - Extrator de Dados e Banco SQLite
Extrai todos os sorteios da API oficial da Caixa e armazena em SQLite.

Uso:
    python megasena_extractor.py              # Extrai tudo do zero
    python megasena_extractor.py --update     # Apenas novos sorteios
"""

import requests
import sqlite3
import json
import time
import argparse
from datetime import datetime

DB_PATH = "megasena.db"
API_BASE = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://loterias.caixa.gov.br",
    "Referer": "https://loterias.caixa.gov.br/",
}

# ──────────────────────────────────────────────
# BANCO DE DADOS
# ──────────────────────────────────────────────

def create_db(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sorteios (
            concurso      INTEGER PRIMARY KEY,
            data          TEXT,
            dezenas       TEXT,       -- JSON array ex: [5,12,23,33,44,58]
            d1 INTEGER, d2 INTEGER, d3 INTEGER,
            d4 INTEGER, d5 INTEGER, d6 INTEGER,
            cidade        TEXT,
            estado        TEXT,
            ganhadores_6  INTEGER DEFAULT 0,
            ganhadores_5  INTEGER DEFAULT 0,
            ganhadores_4  INTEGER DEFAULT 0,
            premio_6      REAL DEFAULT 0,
            premio_5      REAL DEFAULT 0,
            premio_4      REAL DEFAULT 0,
            acumulado     INTEGER DEFAULT 0,
            acumulado_val REAL DEFAULT 0,
            raw_json      TEXT
        );

        CREATE TABLE IF NOT EXISTS meta (
            chave TEXT PRIMARY KEY,
            valor TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_data ON sorteios(data);
        CREATE INDEX IF NOT EXISTS idx_d1 ON sorteios(d1);
        CREATE INDEX IF NOT EXISTS idx_d2 ON sorteios(d2);
        CREATE INDEX IF NOT EXISTS idx_d3 ON sorteios(d3);
        CREATE INDEX IF NOT EXISTS idx_d4 ON sorteios(d4);
        CREATE INDEX IF NOT EXISTS idx_d5 ON sorteios(d5);
        CREATE INDEX IF NOT EXISTS idx_d6 ON sorteios(d6);
    """)
    conn.commit()


# ──────────────────────────────────────────────
# FETCH
# ──────────────────────────────────────────────

def fetch_concurso(numero=None, retries=3):
    """Busca um concurso específico ou o último."""
    url = f"{API_BASE}/{numero}" if numero else f"{API_BASE}/"
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 200:
                return r.json()
            elif r.status_code == 404:
                return None
        except Exception as e:
            if attempt == retries - 1:
                print(f"  ✗ Erro no concurso {numero}: {e}")
            time.sleep(2 ** attempt)
    return None


def parse_concurso(data):
    """Extrai campos relevantes do JSON da Caixa."""
    if not data:
        return None

    dezenas = [int(d) for d in data.get("dezenasSorteadasOrdemSorteio", data.get("listaDezenas", []))]
    dezenas_sorted = sorted(dezenas)

    premiacao = {p["descricaoFaixa"]: p for p in data.get("listaRateioPremio", [])}

    def get_ganhadores(faixa):
        return premiacao.get(faixa, {}).get("numeroDeGanhadores", 0)

    def get_premio(faixa):
        val = premiacao.get(faixa, {}).get("valorPremio", 0)
        return float(val) if val else 0.0

    acumulado_val = data.get("valorArrecadado", 0) or data.get("valorAcumuladoConcurso_0_5", 0) or 0

    return {
        "concurso":      int(data["numero"]),
        "data":          data.get("dataApuracao", ""),
        "dezenas":       json.dumps(dezenas_sorted),
        "d1": dezenas_sorted[0] if len(dezenas_sorted) > 0 else None,
        "d2": dezenas_sorted[1] if len(dezenas_sorted) > 1 else None,
        "d3": dezenas_sorted[2] if len(dezenas_sorted) > 2 else None,
        "d4": dezenas_sorted[3] if len(dezenas_sorted) > 3 else None,
        "d5": dezenas_sorted[4] if len(dezenas_sorted) > 4 else None,
        "d6": dezenas_sorted[5] if len(dezenas_sorted) > 5 else None,
        "cidade":        data.get("nomeMunicipioUFSorteio", ""),
        "estado":        data.get("ufSorteio", ""),
        "ganhadores_6":  get_ganhadores("6 acertos"),
        "ganhadores_5":  get_ganhadores("5 acertos"),
        "ganhadores_4":  get_ganhadores("4 acertos"),
        "premio_6":      get_premio("6 acertos"),
        "premio_5":      get_premio("5 acertos"),
        "premio_4":      get_premio("4 acertos"),
        "acumulado":     1 if data.get("acumulado") else 0,
        "acumulado_val": float(acumulado_val),
        "raw_json":      json.dumps(data, ensure_ascii=False),
    }


def insert_concurso(conn, row):
    conn.execute("""
        INSERT OR REPLACE INTO sorteios
        (concurso, data, dezenas, d1, d2, d3, d4, d5, d6,
         cidade, estado, ganhadores_6, ganhadores_5, ganhadores_4,
         premio_6, premio_5, premio_4, acumulado, acumulado_val, raw_json)
        VALUES
        (:concurso, :data, :dezenas, :d1, :d2, :d3, :d4, :d5, :d6,
         :cidade, :estado, :ganhadores_6, :ganhadores_5, :ganhadores_4,
         :premio_6, :premio_5, :premio_4, :acumulado, :acumulado_val, :raw_json)
    """, row)


# ──────────────────────────────────────────────
# EXTRAÇÃO PRINCIPAL
# ──────────────────────────────────────────────

def get_ultimo_concurso():
    data = fetch_concurso()
    if data:
        return int(data["numero"])
    return None


def get_ultimo_salvo(conn):
    row = conn.execute("SELECT MAX(concurso) FROM sorteios").fetchone()
    return row[0] or 0


def extrair_tudo(conn, inicio=1, fim=None, delay=0.3):
    if fim is None:
        print("🔍 Consultando último concurso disponível...")
        fim = get_ultimo_concurso()
        if not fim:
            print("✗ Não foi possível obter o último concurso.")
            return

    print(f"📥 Extraindo concursos {inicio} a {fim} ({fim - inicio + 1} sorteios)...")
    erros = []

    for num in range(inicio, fim + 1):
        data = fetch_concurso(num)
        if data:
            row = parse_concurso(data)
            if row:
                insert_concurso(conn, row)
                if num % 100 == 0:
                    conn.commit()
                    print(f"  ✓ {num}/{fim} concursos salvos...")
        else:
            erros.append(num)
        time.sleep(delay)

    conn.commit()
    conn.execute("INSERT OR REPLACE INTO meta VALUES ('ultimo_update', ?)",
                 (datetime.now().isoformat(),))
    conn.execute("INSERT OR REPLACE INTO meta VALUES ('ultimo_concurso', ?)", (str(fim),))
    conn.commit()

    total = conn.execute("SELECT COUNT(*) FROM sorteios").fetchone()[0]
    print(f"\n✅ Extração concluída! {total} sorteios no banco.")
    if erros:
        print(f"⚠️  Erros nos concursos: {erros}")


def atualizar(conn):
    ultimo_salvo = get_ultimo_salvo(conn)
    ultimo_api = get_ultimo_concurso()
    if not ultimo_api:
        print("✗ Não foi possível conectar à API.")
        return
    if ultimo_salvo >= ultimo_api:
        print(f"✅ Banco já atualizado (último: {ultimo_salvo}).")
        return
    print(f"🔄 Atualizando do concurso {ultimo_salvo + 1} até {ultimo_api}...")
    extrair_tudo(conn, inicio=ultimo_salvo + 1, fim=ultimo_api)


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extrator Mega Sena")
    parser.add_argument("--update", action="store_true", help="Apenas novos sorteios")
    parser.add_argument("--inicio", type=int, default=1)
    parser.add_argument("--fim", type=int, default=None)
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH)
    create_db(conn)

    if args.update:
        atualizar(conn)
    else:
        extrair_tudo(conn, inicio=args.inicio, fim=args.fim)

    conn.close()
