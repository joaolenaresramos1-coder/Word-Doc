#!/usr/bin/env python3
"""Gera folhas de miniaturas (6x5) das cenas de um edicao.json, na ordem do vídeo, para revisão visual.

Uso:
  python3 revisar_clipes.py producao/<slug>/edicao.json [pasta_saida]

Cada miniatura mostra: nº da cena, minuto aproximado, id do clipe e o começo da busca que o trouxe.
Clipes reprovados (fora do lugar, pessoas em selfie, bicho errado...) vão para "bloqueados" no
plano_busca.json; rodar planejar_cenas.py de novo troca só esses (o resto vem do cache).
"""
import json, os, subprocess, sys, tempfile, shutil

edicao_path = os.path.abspath(sys.argv[1])
base = os.path.dirname(edicao_path)
saida = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(base, "revisao")
os.makedirs(saida, exist_ok=True)
cfg = json.load(open(edicao_path))
tmp = tempfile.mkdtemp()


def esc(t):
    return t.replace("\\", "").replace(":", "\\:").replace("'", "").replace("%", "")


t = 0.0
for i, c in enumerate(cfg["cenas"]):
    arq = os.path.join(base, c["arquivo"])
    rot = esc(f"{i} {t/60:.1f}m {c['id']}")
    rot2 = esc(c.get("busca", "")[:34])
    vf = (f"scale=320:180:force_original_aspect_ratio=increase,crop=320:180,format=yuvj420p,"
          f"drawtext=text='{rot}':fontcolor=yellow:fontsize=13:x=3:y=3:box=1:boxcolor=black@0.6,"
          f"drawtext=text='{rot2}':fontcolor=white:fontsize=12:x=3:y=162:box=1:boxcolor=black@0.6")
    video = not arq.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"))
    cmd = ["ffmpeg", "-v", "error", "-y"] + (["-ss", str(c.get("inicio_no_clipe", 1.0) + 1)] if video else []) + \
          ["-i", arq, "-frames:v", "1", "-vf", vf, os.path.join(tmp, f"{i:04d}.jpg")]
    if subprocess.run(cmd).returncode != 0:  # clipe curto: pega o 1º quadro
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", arq, "-frames:v", "1", "-vf", vf,
                        os.path.join(tmp, f"{i:04d}.jpg")])
    t += c["duracao"]

fs = sorted(os.listdir(tmp))
por = 30
for k in range(0, len(fs), por):
    lst = os.path.join(tmp, "lista.txt")
    with open(lst, "w") as f:
        for x in fs[k:k + por]:
            f.write(f"file '{os.path.join(tmp, x)}'\n")
    out = os.path.join(saida, f"folha_{k//por + 1:02d}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-vf", "tile=6x5:color=black", "-frames:v", "1", out])
    print(out)
shutil.rmtree(tmp, ignore_errors=True)
