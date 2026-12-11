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

args = [a for a in sys.argv[1:] if not a.startswith("--")]
raio = int(sys.argv[sys.argv.index("--raio") + 1]) if "--raio" in sys.argv else 5
saida, seeds = args[0], sorted({int(x) for x in args[1:] if x.isdigit()})
grupos = [[seeds[0]]]
for i in seeds[1:]:
    grupos[-1].append(i) if i - grupos[-1][-1] <= 60 else grupos.append([i])
achados = {}
for g in grupos:
    autores = {x["autor_id"] for x in (bm.pexels_por_id(s) for s in g) if x}
    for i in range(g[0] - raio, g[-1] + raio + 1):
        v = bm.pexels_por_id(i)
        if v and v.get("autor_id") in autores:
            achados[v["id"]] = v
    print(f"série {g[0]}–{g[-1]}: {sum(1 for k in achados if g[0]-raio <= int(k.split(':')[1]) <= g[-1]+raio)} clipes",
          flush=True)
json.dump(list(achados.values()), open(saida, "w"), ensure_ascii=False, indent=1)
print(f"OK: {len(achados)} clipes -> {saida}")
