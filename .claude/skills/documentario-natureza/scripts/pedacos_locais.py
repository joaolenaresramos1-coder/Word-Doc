#!/usr/bin/env python3
"""Corta clipes comprovadamente do local em vários trechos diferentes, para render mais cenas sem repetir imagem.

Quando o banco tem pouco material do lugar (ex.: ~20 min de Lençóis no Pexels para um vídeo de 50 min),
cada clipe longo vira 2, 3 ou mais trechos de N segundos, sem sobreposição. O planejador usa esse arquivo
como fonte "arquivo" ({"q": "locais_pedacos.json", "fontes": "arquivo"}); os trechos saem intercalados
(primeiro o trecho 0 de todos os clipes, depois o 1...), para o mesmo voo de drone não aparecer em sequência.

Uso:
  python3 pedacos_locais.py producao/<slug> candidatos1.json [candidatos2.json ...] [--cena 10] [--saida locais_pedacos.json]

Os candidatos são listas no formato do buscar_midia.py (id, url, titulo, pagina, credito, licenca, duracao).
Clipes que ainda não estão em midia/ são baixados. Revise depois com revisar_clipes.py.
"""
import json
import os
import re
import subprocess
import sys


def duracao(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def main():
    args = sys.argv[1:]
    cena, saida = 10.0, "locais_pedacos.json"
    if "--cena" in args:
        i = args.index("--cena"); cena = float(args[i + 1]); del args[i:i + 2]
    if "--saida" in args:
        i = args.index("--saida"); saida = args[i + 1]; del args[i:i + 2]
    base, entradas = args[0], args[1:]
    os.chdir(base)
    vistos, pool = set(), []
    for f in entradas:
        for c in json.load(open(f)):
            if c["id"] not in vistos and c.get("url"):
                vistos.add(c["id"]); pool.append(c)
    out, falhas = [], 0
    for c in pool:
        nome = os.path.join("midia", re.sub(r"[^A-Za-z0-9_-]", "_", c["id"])[:80] + ".mp4")
        if not (os.path.exists(nome) and os.path.getsize(nome) > 10000):
            subprocess.run(["curl", "-sL", "--max-time", "300", "-o", nome + ".part", c["url"]])
            if os.path.exists(nome + ".part") and os.path.getsize(nome + ".part") > 10000:
                os.replace(nome + ".part", nome)
            else:
                falhas += 1
                continue
        d = duracao(nome)
        if d < cena * 0.65:  # o montador desacelera no máximo 1,6x
            continue
        inicios, t = [], 0.5
        while t + cena <= d - 0.3:
            inicios.append(t); t += cena + 1.0
        for k, t in enumerate(inicios or [0.5]):
            x = dict(c, id=f"{c['id']}#{k}", arquivo_local=nome, inicio=round(t, 2), duracao=round(d, 2), _k=k)
            out.append(x)
    out.sort(key=lambda x: x["_k"])
    for x in out:
        x.pop("_k")
    json.dump(out, open(saida, "w"), ensure_ascii=False, indent=0)
    print(f"{len(pool)} clipes -> {len(out)} trechos ({len(out) * cena / 60:.1f} min); downloads com falha: {falhas}")


if __name__ == "__main__":
    main()
