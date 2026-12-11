#!/usr/bin/env python3
"""Junta a narração final: corta nos capítulos, põe pausas de música e encaixa áudios complementares.

Uso:
  python3 montar_narracao.py producao/<slug>/narracao_plano.json

narracao_plano.json (caminhos relativos à pasta do arquivo):
{
  "saida": "audio/narracao_final.wav",
  "pausa_capitulo": 8,                     # segundos de silêncio (a música sobe sozinha) entre capítulos
  "inicio": 2.0,                            # silêncio antes da primeira palavra
  "trechos": [
    {"audio": "audio/narracao.wav", "frases": "audio/narracao.frases.json", "ate_frase": "A história do nosso grão"},
    {"audio": "audio/narracao.wav", "frases": "audio/narracao.frases.json", "de_frase": "A história do nosso grão", "ate_frase": "Na praia, o vento sopra"},
    {"audio": "audio/complemento_1.wav", "frases": "audio/complemento_1.frases.json"},
    ...
  ]
}
"de_frase"/"ate_frase" = começo da frase onde o trecho começa/termina (achado na transcrição).
Saída: o .wav final e <saida>.frases.json com os tempos já deslocados (para o planejar_cenas.py).
"""
import json, os, re, subprocess, sys, unicodedata


def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in t if unicodedata.category(c) != "Mn"))


def acha(frases, inicio):
    alvo = norm(inicio)
    for i, f in enumerate(frases):
        if norm(f["texto"]).startswith(alvo[: max(12, len(alvo) - 4)]):
            return i
    # tenta juntando com a frase seguinte (o transcritor às vezes corta diferente)
    for i in range(len(frases) - 1):
        if alvo[:20] in norm(frases[i]["texto"] + " " + frases[i + 1]["texto"]):
            return i
    # tolera erros de grafia do transcritor ("oases" no lugar de "oásis"): melhor semelhança no começo da frase
    import difflib
    notas = [(difflib.SequenceMatcher(None, alvo, norm(f["texto"])[:len(alvo)]).ratio(), i) for i, f in enumerate(frases)]
    nota, i = max(notas)
    if nota >= 0.85:
        return i
    raise SystemExit(f"Não achei a frase: {inicio}")


def main():
    plano_path = os.path.abspath(sys.argv[1])
    base = os.path.dirname(plano_path)
    P = lambda x: x if os.path.isabs(x) else os.path.join(base, x)
    pl = json.load(open(plano_path))
    sr = 48000
    tmp = P("audio/_trechos")
    os.makedirs(tmp, exist_ok=True)
    partes, todas, t = [], [], 0.0

    def silencio(seg):
        nonlocal t
        arq = os.path.join(tmp, f"sil_{len(partes):03d}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=mono", "-t", str(seg), arq], check=True)
        partes.append(arq)
        t += seg

    silencio(pl.get("inicio", 2.0))
    for n, tr in enumerate(pl["trechos"]):
        if n > 0:
            silencio(pl.get("pausa_capitulo", 8))
        fr = json.load(open(P(tr["frases"])))
        i0 = acha(fr, tr["de_frase"]) if tr.get("de_frase") else 0
        i1 = acha(fr, tr["ate_frase"]) if tr.get("ate_frase") else len(fr)
        a = 0.0 if i0 == 0 else (fr[i0 - 1]["fim"] + fr[i0]["inicio"]) / 2
        b = None if i1 >= len(fr) else (fr[i1 - 1]["fim"] + fr[i1]["inicio"]) / 2
        arq = os.path.join(tmp, f"tr_{n:03d}.wav")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", P(tr["audio"]), "-ss", f"{a:.3f}"]
        if b is not None:
            cmd += ["-to", f"{b:.3f}"]
        cmd += ["-ac", "1", "-ar", str(sr), "-af", "afade=t=in:d=0.05,areverse,afade=t=in:d=0.15,areverse", arq]
        subprocess.run(cmd, check=True)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                                 capture_output=True, text=True).stdout)
        for f in fr[i0:i1]:
            todas.append({"inicio": round(f["inicio"] - a + t, 2), "fim": round(f["fim"] - a + t, 2), "texto": f["texto"]})
        partes.append(arq)
        t += d
        print(f"trecho {n+1}: {d/60:.2f} min (até {t/60:.2f} min)")
    lista = os.path.join(tmp, "lista.txt")
    open(lista, "w").write("".join(f"file '{x}'\n" for x in partes))
    saida = P(pl["saida"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c:a", "pcm_s16le", saida], check=True)
    json.dump(todas, open(os.path.splitext(saida)[0] + ".frases.json", "w"), ensure_ascii=False, indent=1)
    for x in partes:
        os.remove(x)
    os.remove(lista)
    os.rmdir(tmp)
    print(f"OK -> {saida} ({t/60:.2f} min, {len(todas)} frases)")


if __name__ == "__main__":
    main()
