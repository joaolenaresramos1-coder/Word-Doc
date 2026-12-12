#!/usr/bin/env bash
# Apaga tudo de uma produção depois que o usuário aprovou e baixou o vídeo:
# clipes baixados (Pexels, Mixkit, NASA...), áudios, prévias, rascunhos e arquivos temporários.
# Mantém só: o vídeo final (o próprio usuário apaga) e os textos pequenos (roteiro e descrição).
# Uso: bash limpar_producao.sh producao/<slug>
set -euo pipefail
P="${1:?informe a pasta da produção}"
[ -d "$P" ] || { echo "Pasta não existe: $P"; exit 1; }
antes=$(du -sh "$P" | cut -f1)
rm -rf "$P/midia" "$P/audio" "$P/rascunhos" "$P"/montagem_* "$P"/candidatos*.json
find "$P" -name "*_PREVIA.mp4" -delete
rm -rf "$P/final/partes" "$P/previa_leve.mp4"
depois=$(du -sh "$P" | cut -f1)
echo "Limpo: $P ($antes -> $depois). Restou:"; find "$P" -type f | sed 's/^/  /'
