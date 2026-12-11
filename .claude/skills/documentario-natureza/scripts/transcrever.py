#!/usr/bin/env python3
"""Transcreve a narração com tempo de cada frase, para encaixar as cenas na fala.

Uso:
  python3 transcrever.py narracao.mp3 [--modelo small|medium]
Gera, ao lado do áudio: narracao.frases.json (início, fim, texto de cada frase) e narracao.srt
(legenda pronta para subir no YouTube).
Requer: pip install faster-whisper
"""
import json, os, subprocess, sys, tempfile, wave
import numpy as np
from faster_whisper import WhisperModel

aud = sys.argv[1]
modelo = sys.argv[sys.argv.index("--modelo") + 1] if "--modelo" in sys.argv else "small"
tmp = tempfile.mktemp(suffix=".wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", aud, "-ac", "1", "-ar", "16000", tmp], check=True)
w = wave.open(tmp)
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
os.remove(tmp)
m = WhisperModel(modelo, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, language="pt", vad_filter=True, word_timestamps=True)

frases, atual = [], []
for s in segs:
    for wd in s.words:
        atual.append(wd)
        if wd.word.strip().endswith((".", "?", "!")):
            frases.append(atual)
            atual = []
if atual:
    frases.append(atual)
out = [dict(inicio=round(f[0].start, 2), fim=round(f[-1].end, 2), texto="".join(x.word for x in f).strip()) for f in frases]
base = os.path.splitext(aud)[0]
json.dump(out, open(base + ".frases.json", "w"), ensure_ascii=False, indent=1)


def ts(t):
    return f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(t*1000%1000):03d}"


with open(base + ".srt", "w") as f:
    for i, x in enumerate(out, 1):
        f.write(f"{i}\n{ts(x['inicio'])} --> {ts(x['fim'])}\n{x['texto']}\n\n")
print(f"{len(out)} frases -> {base}.frases.json e {base}.srt")
