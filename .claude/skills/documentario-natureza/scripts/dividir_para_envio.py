#!/usr/bin/env python3
"""Divide o vídeo final em partes que cabem no envio ao usuário (limite de 400–500 MiB por arquivo).

Corta sem recodificar (-c copy, nos quadros-chave), então não perde qualidade; a soma das partes
é o vídeo inteiro. Parte que ainda passar do limite é dividida de novo.
Uso: python3 dividir_para_envio.py <video.mp4> [--limite-mib 380]
Saída: <pasta do vídeo>/partes/parte_01.mp4, parte_02.mp4, ...
"""
import argparse
import os
import subprocess
import sys


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cortar(arq, pasta, segundos, prefixo):
    os.makedirs(pasta, exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", arq, "-map", "0", "-c", "copy",
                    "-f", "segment", "-segment_time", f"{segundos:.1f}", "-reset_timestamps", "1",
                    os.path.join(pasta, prefixo + "%03d.mp4")], check=True)
    return sorted(os.path.join(pasta, f) for f in os.listdir(pasta) if f.startswith(prefixo))


def dividir(arq, pasta, limite, prefixo, nivel=0):
    tam, dur = os.path.getsize(arq), duracao(arq)
    if tam <= limite:
        return [arq]
    segundos = max(10.0, dur * (limite * 0.75) / tam)  # folga: o bitrate varia muito entre cenas
    partes = cortar(arq, pasta, segundos, f"{prefixo}{nivel}_")
    saida = []
    for i, p in enumerate(partes):
        saida += dividir(p, pasta, limite, f"{prefixo}{nivel}_{i}_", nivel + 1)
    if nivel:
        os.remove(arq)
    return saida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--limite-mib", type=float, default=380)
    a = ap.parse_args()
    pasta = os.path.join(os.path.dirname(os.path.abspath(a.video)), "partes")
    if os.path.isdir(pasta) and os.listdir(pasta):
        sys.exit(f"A pasta {pasta} já tem arquivos; apague-a antes.")
    partes = dividir(a.video, pasta, a.limite_mib * 2**20, "t")
    total = 0.0
    for n, p in enumerate(partes, 1):
        final = os.path.join(pasta, f"parte_{n:02d}.mp4")
        os.rename(p, final)
        total += duracao(final)
        print(f"{final}  {os.path.getsize(final) / 2**20:.0f} MiB")
    print(f"{len(partes)} partes, {total / 60:.1f} min (original {duracao(a.video) / 60:.1f} min)")


if __name__ == "__main__":
    main()
