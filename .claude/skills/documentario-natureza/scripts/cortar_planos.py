#!/usr/bin/env python3
"""Divide vídeos longos do próprio lugar (ex.: Wikimedia Commons) nos seus planos, um arquivo por plano.

Uso:
  python3 cortar_planos.py producao/<slug>/commons_baixados.json producao/<slug>/commons_planos.json

Entrada: lista JSON com {"arquivo": "midia/commons/x.webm", "titulo", "pagina", "licenca", "autor", "credito"}
(caminhos relativos à pasta do JSON). Cada vídeo é cortado onde a imagem muda de plano (detecção de cena do
ffmpeg; "pedacos_fixos": true corta em fatias de ~8 s); planos com menos de 4 s são descartados e planos longos (>14 s) viram pedaços de ~8 s.
Saída: candidatos no formato do buscar_midia.py com "arquivo_local" — servem como fonte "arquivo" no
plano_busca.json: {"q": "commons_planos.json", "fontes": "arquivo"}. Cada plano tem id próprio, então
nenhuma imagem se repete.
"""
import json, os, re, subprocess, sys

entrada, saida = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
base = os.path.dirname(entrada)
LIMIAR = 0.30
MIN, MAX, PEDACO = 4.0, 14.0, 8.0


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def cortes(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-vf", f"select='gt(scene,{LIMIAR})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


out = []
for v in json.load(open(entrada)):
    arq = os.path.join(base, v["arquivo"])
    if not os.path.exists(arq) or os.path.getsize(arq) < 100000:
        print("faltando:", v["arquivo"])
        continue
    total = dur(arq)
    if v.get("pedacos_fixos"):  # vídeo sem cortes secos (fusões contínuas, time-lapse de satélite): fatias fixas
        marcas = [0.0, total]
    else:
        marcas = [0.0] + [t for t in cortes(arq) if 0.5 < t < total - 0.5] + [total]
    planos = []
    for a, b in zip(marcas[:-1], marcas[1:]):
        a, b = a + 0.3, b - 0.3  # longe da emenda (fusões do vídeo original)
        if b - a < MIN:
            continue
        while b - a > MAX:  # plano longo: vários pedaços
            planos.append((a, a + PEDACO))
            a += PEDACO
        if b - a >= MIN:
            planos.append((a, b))
    pasta = os.path.join(os.path.dirname(arq), "planos")
    os.makedirs(pasta, exist_ok=True)
    nome = os.path.splitext(os.path.basename(arq))[0][:50]
    for k, (a, b) in enumerate(planos):
        rel = os.path.join(os.path.dirname(v["arquivo"]), "planos", f"{nome}_{k:02d}.mp4")
        dest = os.path.join(base, rel)
        if not os.path.exists(dest):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-to", f"{b:.2f}", "-i", arq, "-an",
                            "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dest])
        out.append(dict(fonte="wikimedia", id=f"commons:{nome}#{k}", titulo=v.get("titulo", ""),
                        url="", pagina=v.get("pagina", ""), arquivo_local=rel, duracao=round(b - a, 2), inicio=0.0,
                        licenca=v.get("licenca", ""), autor=v.get("autor", ""), credito=v.get("credito", "")))
    print(f"{nome}: {total:.0f}s -> {len(planos)} planos")
json.dump(out, open(saida, "w"), ensure_ascii=False, indent=1)
print(f"OK: {len(out)} planos -> {saida}")
