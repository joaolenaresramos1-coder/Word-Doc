#!/usr/bin/env python3
"""Acha mais clipes de uma mesma filmagem no Pexels sondando os números vizinhos de clipes já confirmados.

Uso:
  python3 sondar_series.py saida.json 2728085 32961625 34786806 ... [--raio 40]

Quem sobe vários vídeos de um lugar de uma vez recebe números seguidos; muitos não têm o nome do lugar no
título e não aparecem na busca. Para cada série (sementes a menos de 60 números uma da outra), consulta os
números entre a menor e a maior semente (+/- raio) e guarda os vídeos horizontais do MESMO autor das sementes.
A saída serve como fonte "arquivo" no plano_busca.json: {"q": "clipes_locais.json", "fontes": "arquivo"}.
Sempre revisar as miniaturas depois: o mesmo autor pode ter filmado outro lugar no mesmo dia.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buscar_midia as bm  # noqa: E402

argv = sys.argv[1:]
raio = 5
if "--raio" in argv:
    k = argv.index("--raio")
    raio = int(argv[k + 1])
    del argv[k:k + 2]  # o valor do raio não é semente
args = [a for a in argv if not a.startswith("--")]
saida, seeds = args[0], sorted({int(x) for x in args[1:] if x.isdigit()})
grupos = [[seeds[0]]]
for i in seeds[1:]:
    grupos[-1].append(i) if i - grupos[-1][-1] <= 60 else grupos.append([i])
from concurrent.futures import ThreadPoolExecutor
achados = {}
if os.path.exists(saida):  # retoma de onde parou
    achados = {v["id"]: v for v in json.load(open(saida))}
with ThreadPoolExecutor(2) as pool:  # mais que 2 em paralelo o Pexels responde 429 (excesso de pedidos)
    for g in grupos:
        autores = {x["autor_id"] for x in pool.map(bm.pexels_por_id, g) if x}
        ids = [i for i in range(g[0] - raio, g[-1] + raio + 1) if f"pexels:{i}" not in achados]
        novos = [v for v in pool.map(bm.pexels_por_id, ids) if v and v.get("autor_id") in autores]
        for v in novos:
            achados[v["id"]] = v
        json.dump(list(achados.values()), open(saida, "w"), ensure_ascii=False, indent=1)  # grava a cada série
        print(f"série {g[0]}–{g[-1]}: +{len(novos)} clipes (total {len(achados)})", flush=True)
print(f"OK: {len(achados)} clipes -> {saida}")
