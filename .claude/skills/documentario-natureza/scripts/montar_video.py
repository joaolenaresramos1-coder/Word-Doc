#!/usr/bin/env python3
"""Monta o documentário a partir de um plano de edição (JSON) + narração + trilha.

Uso:
  python3 montar_video.py producao/<slug>/edicao.json [--previa]

--previa renderiza em 960x540 e preset ultrafast (para conferir rápido).

Formato do edicao.json (caminhos relativos à pasta do JSON):
{
  "saida": "final/Titulo do video.mp4",
  "narracao": "audio/narracao.mp3",
  "narracao_inicio": 1.0,            # segundos de imagem antes da 1ª palavra
  "cauda": 8.0,                      # segundos de imagem + música depois da última palavra
  "musicas": ["audio/trilha1.mp3", "audio/trilha2.mp3"],
  "volume_musica": 0.22,             # 0.15–0.30; a música ainda é abaixada sob a voz
  "grade": "natural",                # natural | cinema (cinema = contraste + vinheta, como 'Rios voadores')
  "fusao": 0.8,                      # duração da fusão entre cenas (s)
  "ajustar_a_narracao": true,        # estica/encolhe as cenas proporcionalmente para fechar com a narração
  "titulo": {"texto": "AMAZÔNIA", "subtitulo": "Os rios que voam", "inicio": 18, "duracao": 7},
  "textos": [ {"texto": "INSCREVA-SE", "inicio": 600, "duracao": 5, "pos": "baixo"} ],
  "cenas": [
    {"arquivo": "midia/pexels_123.mp4", "id": "pexels:123", "inicio_no_clipe": 2.0, "duracao": 7.5,
     "legenda": "Rio Negro, Amazonas", "credito": "Fulano / Pexels"},
    {"arquivo": "midia/foto.jpg", "id": "inat:99", "duracao": 6, "legenda": "Boto-cor-de-rosa", "credito": "..."}
  ]
}
Regras que o script garante:
  * o mesmo "id" não pode aparecer duas vezes (a menos que a cena tenha "repetir_ok": true);
  * todo plano é recortado para preencher 16:9 (sem tarjas pretas);
  * fotos ganham movimento lento (pan) para não ficarem paradas;
  * música abaixa sozinha quando a voz fala (sidechain) e o mix final sai em -14 LUFS.
"""
import json, math, os, subprocess, sys, tempfile, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(AQUI, "..", "assets", "fontes")
SERIFA = os.path.join(FONTES, "CormorantGaramond.ttf")
TITULO = os.path.join(FONTES, "Cinzel.ttf")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")
LOTE = 10  # cenas por lote (fusões dentro do lote; corte seco entre lotes)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(" ".join(cmd)[:3000] + "\n" + r.stderr[-4000:])
        raise SystemExit("ffmpeg falhou")
    return r


def dur(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip())


def esc(t):
    """Escapa texto para o drawtext do ffmpeg."""
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%").replace(",", "\\,")


def fade_alpha(ini, fim, f=0.6):
    return f"if(lt(t,{ini}),0,if(lt(t,{ini+f}),(t-{ini})/{f},if(lt(t,{fim-f}),1,if(lt(t,{fim}),({fim}-t)/{f},0))))"


def filtro_cena(i, c, W, H, fps, grade, escala):
    d = c["_dur"]
    f = []
    if c["_img"]:
        # foto: amplia 12% e faz um pan lento, alternando a direção
        f.append(f"scale={int(W*1.12)}:{int(H*1.12)}:force_original_aspect_ratio=increase")
        f.append(f"crop={int(W*1.12)}:{int(H*1.12)}")
        dx = int(W * 0.12)
        x = f"{dx}*t/{d}" if i % 2 == 0 else f"{dx}-{dx}*t/{d}"
        f.append(f"crop={W}:{H}:'{x}':{int(H*0.06)}")
    else:
        f.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    f.append(f"fps={fps},setsar=1,format=yuv420p")
    if grade == "cinema":
        f.append("eq=contrast=1.08:saturation=0.90:gamma=0.97,vignette=PI/4.5")
    else:
        f.append("eq=contrast=1.03:saturation=1.04,vignette=PI/6")
    if c.get("legenda"):
        tam = int(30 * escala)
        a = fade_alpha(1.0, max(2.5, d - 1.0))
        f.append(f"drawtext=fontfile='{SERIFA}':text='{esc(c['legenda'])}':fontsize={tam}:fontcolor=white:"
                 f"x={int(48*escala)}:y=h-{int(84*escala)}:alpha='{a}':shadowcolor=black@0.6:shadowx=1:shadowy=1")
        larg = int(min(len(c["legenda"]) * tam * 0.42, W * 0.5))
        f.append(f"drawbox=x={int(48*escala)}:y=ih-{int(46*escala)}:w={larg}:h={max(1,int(1.5*escala))}:"
                 f"color=white@0.8:t=fill:enable='between(t,1.4,{max(2.6, d-1.2)})'")
    if c.get("credito"):
        f.append(f"drawtext=fontfile='{SERIFA}':text='{esc(c['credito'])}':fontsize={int(17*escala)}:"
                 f"fontcolor=white@0.65:x=w-tw-{int(30*escala)}:y=h-{int(36*escala)}:alpha='{fade_alpha(0.8, d-0.8)}'")
    return ",".join(f)


def render_lote(cenas, idx0, saida, cfg, W, H, fps, escala, preset):
    fus = cfg.get("fusao", 0.8)
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for c in cenas:
        if c["_img"]:
            cmd += ["-loop", "1", "-framerate", str(fps), "-t", f"{c['_dur']:.3f}", "-i", c["_path"]]
        else:
            src = c["_src_dur"]
            ini = min(c.get("inicio_no_clipe", 0.0), max(0.0, src - 1))
            disp = src - ini
            if disp < c["_dur"]:
                c["_lento"] = min(c["_dur"] / disp, 1.6)  # câmera lenta até 1,6x; se ainda faltar, repete
                if disp * c["_lento"] < c["_dur"]:
                    cmd += ["-stream_loop", "-1"]
            cmd += ["-ss", f"{ini:.3f}", "-i", c["_path"]]
    fg = []
    for k, c in enumerate(cenas):
        lento = c.get("_lento", 1.0)
        pre = f"setpts={lento:.4f}*(PTS-STARTPTS)," if lento != 1.0 else "setpts=PTS-STARTPTS,"
        fg.append(f"[{k}:v]{pre}trim=duration={c['_dur']:.3f},setpts=PTS-STARTPTS,"
                  f"{filtro_cena(idx0+k, c, W, H, fps, cfg.get('grade','natural'), escala)}[v{k}]")
    atual, acum = "v0", cenas[0]["_dur"]
    for k in range(1, len(cenas)):
        off = acum - fus
        fg.append(f"[{atual}][v{k}]xfade=transition=fade:duration={fus}:offset={off:.3f}[x{k}]")
        atual, acum = f"x{k}", acum + cenas[k]["_dur"] - fus
    cmd += ["-filter_complex", ";".join(fg), "-map", f"[{atual}]", "-an", "-c:v", "libx264", "-preset", preset,
            "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(fps), saida]
    sh(cmd)
    return acum


def main():
    plano = os.path.abspath(sys.argv[1])
    previa = "--previa" in sys.argv
    base = os.path.dirname(plano)
    cfg = json.load(open(plano))
    W, H, fps = (960, 540, 30) if previa else (cfg.get("largura", 1920), cfg.get("altura", 1080), cfg.get("fps", 30))
    escala = W / 1920
    preset = "ultrafast" if previa else "veryfast"
    p = lambda x: x if os.path.isabs(x) else os.path.join(base, x)

    # ---- validação: nada de clipe repetido
    vistos = {}
    for n, c in enumerate(cfg["cenas"]):
        cid = c.get("id") or c["arquivo"]
        if cid in vistos and not c.get("repetir_ok"):
            raise SystemExit(f"Cena {n} repete o clipe {cid} (já usado na cena {vistos[cid]}). Troque por material novo.")
        vistos[cid] = n
        c["_path"] = p(c["arquivo"])
        c["_img"] = c["_path"].lower().endswith(IMG_EXT)
        c["_src_dur"] = None if c["_img"] else dur(c["_path"])

    fus = cfg.get("fusao", 0.8)
    narr = p(cfg["narracao"]) if cfg.get("narracao") else None
    nd = dur(narr) if narr else 0
    ini_n = cfg.get("narracao_inicio", 1.0)
    cauda = cfg.get("cauda", 8.0)
    alvo = ini_n + nd + cauda
    lotes = [cfg["cenas"][i:i+LOTE] for i in range(0, len(cfg["cenas"]), LOTE)]
    soma = sum(c["duracao"] for c in cfg["cenas"]) - sum((len(l) - 1) * fus for l in lotes)
    fator = alvo / soma if (narr and cfg.get("ajustar_a_narracao", True)) else 1.0
    for c in cfg["cenas"]:
        c["_dur"] = max(2.0, c["duracao"] * fator)
    print(f"{len(cfg['cenas'])} cenas, narração {nd/60:.1f} min, ajuste de duração x{fator:.3f}")

    tmp = tempfile.mkdtemp(prefix="montagem_", dir=base)
    partes, t0 = [], 0.0
    for li, l in enumerate(lotes):
        out = os.path.join(tmp, f"lote_{li:03d}.mp4")
        d = render_lote(l, li * LOTE, out, cfg, W, H, fps, escala, preset)
        partes.append(out)
        t0 += d
        print(f"  lote {li+1}/{len(lotes)} pronto ({t0/60:.1f} min)", flush=True)
    lista = os.path.join(tmp, "lista.txt")
    open(lista, "w").write("".join(f"file '{x}'\n" for x in partes))
    video = os.path.join(tmp, "video.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", video])
    total = dur(video)

    # ---- textos por cima (título, chamadas)
    vf = []
    if cfg.get("titulo"):
        t = cfg["titulo"]
        a, b = t.get("inicio", 0), t.get("inicio", 0) + t.get("duracao", 7)
        txt = " ".join(t["texto"].upper())  # espaçamento largo entre letras
        vf.append(f"drawtext=fontfile='{TITULO}':text='{esc(txt)}':fontsize={int(92*escala)}:fontcolor=white:"
                  f"x=(w-tw)/2:y=(h-th)/2-{int(20*escala)}:alpha='{fade_alpha(a, b, 1.2)}':shadowcolor=black@0.5:shadowx=2:shadowy=2")
        vf.append(f"drawbox=x=iw/2-{int(110*escala)}:y=ih/2+{int(48*escala)}:w={int(220*escala)}:h={max(1,int(2*escala))}:"
                  f"color=white@0.85:t=fill:enable='between(t,{a+0.8},{b-0.8})'")
        if t.get("subtitulo"):
            vf.append(f"drawtext=fontfile='{SERIFA}':text='{esc(t['subtitulo'])}':fontsize={int(34*escala)}:fontcolor=white:"
                      f"x=(w-tw)/2:y=h/2+{int(78*escala)}:alpha='{fade_alpha(a+0.6, b, 1.2)}'")
    for t in cfg.get("textos", []):
        a, b = t["inicio"], t["inicio"] + t.get("duracao", 5)
        y = f"h-{int(150*escala)}" if t.get("pos", "baixo") == "baixo" else "(h-th)/2"
        vf.append(f"drawtext=fontfile='{TITULO}':text='{esc(t['texto'])}':fontsize={int(t.get('tamanho', 46)*escala)}:"
                  f"fontcolor=white:x=(w-tw)/2:y={y}:alpha='{fade_alpha(a, b, 0.7)}':shadowcolor=black@0.6:shadowx=2:shadowy=2")
    vf.append(f"fade=t=in:st=0:d=1.2,fade=t=out:st={total-2.5:.2f}:d=2.5")

    # ---- áudio: narração + trilha com ducking + loudness
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video]
    ai = 1
    af = []
    if narr:
        cmd += ["-i", narr]
        af.append(f"[{ai}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(ini_n*1000)}|{int(ini_n*1000)},"
                  f"apad=whole_dur={total:.2f},asplit=2[voz][chave]")
        ai += 1
    mus = [p(m) for m in cfg.get("musicas", [])]
    if mus:
        # cada faixa toca inteira, na ordem; a lista recomeça se ainda faltar música (sem cortar faixa ao meio)
        durs = [dur(m) for m in mus]
        seq, soma, k = [], 0.0, 0
        while soma < total + 4:
            seq.append(mus[k % len(mus)])
            soma += durs[k % len(mus)] - 4
            k += 1
        mus = seq
        for m in mus:
            cmd += ["-i", m]
        cad = "".join(f"[{ai+k}:a]aformat=sample_rates=48000:channel_layouts=stereo[m{k}];" for k in range(len(mus)))
        if len(mus) > 1:
            atual = "m0"
            for k in range(1, len(mus)):
                cad += f"[{atual}][m{k}]acrossfade=d=4[mc{k}];"
                atual = f"mc{k}"
        else:
            atual = "m0"
        af.append(cad + f"[{atual}]atrim=0:{total:.2f},volume={cfg.get('volume_musica', 0.22)},"
                  f"afade=t=in:d=2,afade=t=out:st={total-6:.2f}:d=6[mus]")
        if narr:
            af.append("[mus][chave]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=900[musd]")
            af.append("[voz][musd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        else:
            af.append("[mus]loudnorm=I=-14:TP=-1.5[a]")
    elif narr:
        af.append("[voz]anullsink;[chave]loudnorm=I=-14:TP=-1.5[a]")
    saida = p(cfg.get("saida", "final.mp4"))
    if previa:
        saida = os.path.splitext(saida)[0] + "_PREVIA.mp4"
    os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
    cmd += ["-filter_complex", f"[0:v]{','.join(vf)}[v]" + (";" + ";".join(af) if af else ""), "-map", "[v]"]
    if af:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-t", f"{total:.2f}", saida]
    sh(cmd)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"OK -> {saida} ({total/60:.1f} min)")


if __name__ == "__main__":
    main()
