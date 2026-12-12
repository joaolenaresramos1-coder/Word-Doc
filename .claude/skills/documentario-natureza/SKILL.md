---
name: documentario-natureza
description: Use ao criar roteiro, narração ou vídeo para o canal de documentários de natureza do usuário (estilo dos vídeos "Rios voadores", "Atacama" e "Oceano Vivo"); vídeos de no mínimo 50 minutos, narrador calmo em terceira pessoa, somente clipes de vídeo reais do próprio lugar, de bancos livres (Pexels, Mixkit, NASA, Wikimedia Commons, Archive.org). Também ao buscar clipes, montar, revisar ou limpar uma produção do canal.
---

# Documentário de natureza (canal do usuário)

Antes de qualquer coisa, leia `APRENDIZADOS.md` (nesta pasta): ali estão as correções que o
usuário já pediu e as calibrações medidas. Elas valem mais do que este arquivo.

Exemplos reais do estilo: `referencias/transcricoes/` (transcrição automática dos 3 vídeos de referência).

O relatório completo da análise dos vídeos de referência está em `relatorio/RELATORIO-como-fazer-os-videos.md`
(na raiz do repositório). Detalhes de cada etapa ficam em `referencias/`.

## Regras fixas (pedidas pelo usuário)
1. **Duração mínima: 50 minutos.** A narração do usuário roda a ~125–145 palavras/min,
   então o roteiro tem **6.500 a 7.500 palavras** (confira a calibração mais recente em APRENDIZADOS.md).
   Conte as palavras antes de entregar. Faltou? Acrescente capítulos com fatos verificados, nunca enchimento.
2. **Entregar ao usuário só a parte narrada** (`roteiro_narracao.txt`): sem títulos de capítulo,
   sem indicações de cena, parágrafos separados por linha em branco. Ele gera a voz com isso.
3. **Uma chamada de like + inscrição** curta (15–20 s, 35–50 palavras), no fim do primeiro grande
   momento de descoberta (entre 8 e 12 min), escrita na voz do narrador e ligada ao assunto.
   No fim, um convite curto para comentar. Modelos em `referencias/chamadas-like-inscricao.md`.
4. **Nada de imagem repetida.** Cada clipe entra uma vez por vídeo (o `montar_video.py` recusa
   repetição) e se evita clipe já usado em vídeos anteriores (`historico_clipes.json`).
   Aprovação: `checar_repeticao.py` abaixo de 3%.
5. **Só clipes de vídeo, e do próprio lugar. NUNCA foto** (nem foto com movimento, nem foto da NASA,
   nem do iNaturalist/Wikimedia) — o usuário exigiu: "é sem foto, igual nos vídeos, somente clipes".
   A base do vídeo são clipes filmados no lugar do tema. Complemento (outro clipe) só quando mostra
   exatamente o que a frase diz E parece o lugar (areia voando, chuva, mangue, a espécie certa).
   Nada sem ligação com o lugar: laboratório, projetor, satélite em 3D, flor de jardim, pasto, cidade,
   deserto de outro país, floresta de pinheiro. Sem vídeo do bicho citado? Mostre o lugar onde ele vive.
   Legenda de lugar só quando a página do clipe confirma o local.
6. **Depois que o usuário aprovar e baixar o vídeo:** apagar clipes, áudios, prévias e rascunhos
   com `scripts/limpar_producao.sh producao/<slug>`. O vídeo final o próprio usuário apaga.
7. Se algum banco de imagens não funcionar (sem chave, bloqueio, erro), **avise o usuário** e diga qual.

## Fluxo de trabalho
Pasta de cada vídeo: `producao/<slug>/` (fica fora do git; veja `.gitignore`).

1. **Pesquisa e roteiro** → `referencias/estilo-narracao.md`.
   - Pesquise na web cada número, data e nome; use "cerca de", "estima-se" quando as fontes variam.
   - Monte 16–18 capítulos de 350–450 palavras (~3 min cada) em torno de **uma pergunta-guia** e **um fio condutor**
     (uma gota, um animal, a comida, uma onda) que volta no final.
   - Salve `roteiro_narracao.txt` (só narração), `roteiro_marcado.md` (capítulos + ideias de imagem
     por parágrafo + fontes) e `descricao_youtube.txt` (resumo, capítulos com tempo, fontes, créditos).
   - Envie o `.txt` ao usuário e espere a narração.
2. **Narração recebida** → salve em `producao/<slug>/audio/narracao.mp3` e rode
   `python3 scripts/transcrever.py audio/narracao.mp3` (gera `.frases.json` e `.srt`).
   Anote em APRENDIZADOS.md as palavras/min reais desta voz.
3. **Plano de cenas** → `referencias/edicao-visual.md`. Uma cena a cada ~6–8 s (≈ 400–480 cenas
   para 50 min). Para cada grupo de frases, 2–3 buscas em inglês + nome científico:
   `python3 scripts/buscar_midia.py "pink river dolphin" --tipo video --saida producao/<slug>/candidatos.json`
   Escolha, baixe para `producao/<slug>/midia/` e escreva `edicao.json` (formato no topo de `montar_video.py`).
   Clipes do lugar primeiro: busque o nome do lugar e das cidades vizinhas em várias páginas e rode
   `scripts/sondar_series.py` com os clipes confirmados para achar o resto de cada filmagem.
   Se houver pouco material do lugar, corte cada clipe local em vários trechos com `scripts/pedacos_locais.py`
   (fonte `{"q": "locais_pedacos.json", "fontes": "arquivo"}`) e complete só com cenas neutras (céu, chuva, mar),
   que o planejador reveza a cada cena. Peça ao usuário, logo no início, os vídeos do lugar que o servidor não baixa.
   Depois revise as miniaturas (`scripts/revisar_clipes.py`) e bloqueie o que não for do lugar; repita até a
   rodada não trazer clipe novo reprovado (revise só as cenas novas de cada rodada).
   Antes da versão final rode `scripts/achar_duplicatas.py producao/<slug>/edicao.json`: o mesmo autor às vezes
   publica a mesma filmagem duas vezes com ids diferentes.
4. **Trilha**: 3–5 faixas ambientes, sem batida, de licença livre (veja `referencias/fontes-de-midia.md`),
   trocando a cada capítulo ou dois. Crédito na descrição.
5. **Prévia**: `python3 scripts/montar_video.py producao/<slug>/edicao.json --previa`, confira quadros
   espalhados (extraia com ffmpeg e olhe), corrija.
6. **Final**: rode sem `--previa`; depois `python3 scripts/checar_repeticao.py <video>`; envie ao usuário
   com `descricao_youtube.txt`, `comentario_creditos.txt` e o `.srt`. O envio aceita no máximo 400–500 MiB por
   arquivo e o vídeo de 50 min em 1080p tem ~3,7 GB: divida com `python3 scripts/dividir_para_envio.py <video>`
   (sem recodificar, sem perder qualidade) e diga ao usuário para juntar as partes em ordem no editor dele.
7. **Aprovado e baixado**: `python3 scripts/checar_repeticao.py --registrar producao/<slug>/edicao.json`,
   `bash scripts/limpar_producao.sh producao/<slug>`, atualize APRENDIZADOS.md e faça commit da skill.

## Autoatualização (obrigatório)
- Toda vez que o usuário aprovar, reprovar ou pedir mudança, registre em `APRENDIZADOS.md`
  (data, vídeo, o que foi pedido, a regra nova). Se a mesma correção aparecer duas vezes,
  promova-a para "Regras fixas" acima.
- Se um banco de imagens mudar (passou a funcionar, bloqueou, mudou a API), atualize a tabela de
  `referencias/fontes-de-midia.md` e o `scripts/buscar_midia.py`.
- Ao descobrir uma busca que rendeu bons clipes para um tema, anote em `referencias/fontes-de-midia.md`
  (seção "Buscas que funcionaram").
- Faça commit dessas mudanças no repositório no fim de cada produção.
