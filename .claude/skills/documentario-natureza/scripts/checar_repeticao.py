#!/usr/bin/env python3
"""Confere se um vídeo repete imagens (o defeito principal do vídeo do Atacama) e mantém o histórico do canal.

Uso:
  python3 checar_repeticao.py video.mp4                 # mede repetição no vídeo pronto
  python3 checar_repeticao.py --registrar edicao.json   # grava os clipes usados em historico_clipes.json

Critério de aprovação: menos de 3% das amostras com cópia a 30 s ou mais de distância.
(Medido nos vídeos antigos: Rios voadores 0%, Oceano Vivo 5%, Atacama 35%.)
"""
import json, os, subprocess, sys, tempfile, datetime
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(AQUI, "..", "historico_clipes.json")


def medir(video, passo=2.0):
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=1/{passo},crop=iw*0.7:ih*0.7,scale=64:36,format=gray",  # centro: a vinheta igualava tudo
                    os.path.join(tmp, "%05d.png")], check=True)
    fs = sorted(os.listdir(tmp))
    H, liso = [], []
    for f in fs:
        a = np.asarray(Image.open(os.path.join(tmp, f)).convert("L").resize((17, 16)), dtype=np.int16)
        H.append((a[:, 1:] > a[:, :-1]).flatten())
        # quadro escuro (fade) ou sem detalhe (céu liso, areia branca lisa): o hash não distingue, não conta
        liso.append(a.mean() < 25 or np.abs(a[:, 1:] - a[:, :-1]).mean() < 2.5)
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    H = np.array(H)
    n = len(H)
    dist = (H[:, None, :] != H[None, :, :]).sum(-1)
    idx = np.arange(n)
    longe = np.abs(idx[:, None] - idx[None, :]) * passo >= 30
    ok = ~np.array(liso)
    longe = longe & ok[:, None] & ok[None, :]
    rep = ((dist <= 20) & longe).any(1)
    pct = 100 * rep.sum() / max(n, 1)
    print(f"{n} amostras, {rep.sum()} repetidas ({pct:.1f}%)")
    for i in np.where(rep)[0][:15]:
        js = np.where((dist[i] <= 20) & longe[i])[0]
        print(f"  {int(i*passo//60):02d}:{int(i*passo%60):02d} reaparece em " +
              ", ".join(f"{int(j*passo//60):02d}:{int(j*passo%60):02d}" for j in js[:5]))
    print("APROVADO" if pct < 3 else "REPROVADO: troque os trechos repetidos por material novo")
    return pct


def registrar(plano):
    cfg = json.load(open(plano))
    try:
        h = json.load(open(HIST))
    except Exception:
        h = {}
    nome = os.path.basename(cfg.get("saida", plano))
    hoje = datetime.date.today().isoformat()
    for c in cfg["cenas"]:
        cid = c.get("id") or c["arquivo"]
        h.setdefault(cid, []).append(f"{hoje} {nome}")
    json.dump(h, open(HIST, "w"), ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{len(cfg['cenas'])} clipes registrados em historico_clipes.json ({len(h)} no total)")


if __name__ == "__main__":
    if sys.argv[1] == "--registrar":
        registrar(sys.argv[2])
    else:
        medir(sys.argv[1])
