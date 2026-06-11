import sqlite3, json

conn = sqlite3.connect("megasena.db")
rows = conn.execute("SELECT concurso, data, dezenas, acumulado FROM sorteios ORDER BY concurso").fetchall()
sorteios = [
    {"concurso": r[0], "data": r[1], "dezenas": json.loads(r[2]), "acumulado": r[3]}
    for r in rows
]
with open("sorteios.json", "w") as f:
    json.dump(sorteios, f)
print(f"{len(sorteios)} sorteios exportados → sorteios.json")