#!/usr/bin/env python3
"""Acha cenas do edicao.json que mostram a MESMA filmagem com ids diferentes (o autor publicou duas vezes).

No Pexels, quem filmou um lugar às vezes sobe o mesmo voo de drone duas vezes (ex.: Lençóis: séries 32961xxx e
34786xxx de Victor Silva). O planejador vê ids diferentes e usa os dois. Rode antes da versão final e ponha o
segundo id de cada par em "bloqueados".

Uso:  python3 achar_duplicatas.py producao/<slug>/edicao.json
"""
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image


def quadro(arq, t):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", arq, "-frames:v", "1",
                        "-vf", "scale=64:36,format=gray", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if not r.stdout:
        return None
    a = np.asarray(Image.open(io.BytesIO(r.stdout)).convert("L").resize((17, 16)), dtype=np.int16)
    return (a[:, 1:] > a[:, :-1]).flatten(), np.abs(a[:, 1:] - a[:, :-1]).mean()


def main():
    plano = os.path.abspath(sys.argv[1])
    os.chdir(os.path.dirname(plano))
    cenas = json.load(open(plano))["cenas"]
    H = []
    for x in cenas:
        hs = [quadro(x["arquivo"], x.get("inicio_no_clipe", 0) + x["duracao"] * f) for f in (0.2, 0.5, 0.8)]
        H.append([h for h in hs if h and h[1] > 2.5])  # quadros sem detalhe não servem para comparar
    n = 0
    for i in range(len(cenas)):
        for j in range(i + 1, len(cenas)):
            if cenas[i]["id"].split("#")[0] == cenas[j]["id"].split("#")[0]:
                continue
            d = min(((a != b).sum() for a, _ in H[i] for b, _ in H[j]), default=999)
            if d <= 12:
                n += 1
                print(f"cena {i} {cenas[i]['id']}  =  cena {j} {cenas[j]['id']}  (distância {d})")
    print("nenhuma duplicata" if n == 0 else f"{n} par(es): bloqueie o segundo id de cada um e replaneje")


if __name__ == "__main__":
    main()
