# Fontes de imagem, vídeo e música

Situação testada no servidor na nuvem em **11/12/2026**. Atualize esta tabela sempre que algo mudar.

| Fonte | O que tem | Licença | Situação | Como |
|---|---|---|---|---|
| **Pexels** | maior acervo de vídeo de natureza em 4K/1080p | Pexels License (uso livre, sem crédito obrigatório; damos crédito mesmo assim) | **funciona** (chave salva no ambiente da nuvem) | `buscar_midia.py --fontes pexels`; o script já filtra só vídeo horizontal, de 1280 px para cima, preferindo 1080p |
| **Mixkit** | vídeo 1080p/4K curado, bom para paisagem, água, floresta, céu | Mixkit Free License | funciona | busca por uma palavra-chave em inglês (`waterfall`, `rainforest`, `desert`) |
| **NASA Image and Video Library** | Terra vista do espaço, satélite, furacões, auroras, queimadas | domínio público | funciona | `--fontes nasa` |
| **NASA SVS** | visualizações científicas: correntes, vapor d'água, nuvens, gelo, globo girando | domínio público (dar crédito) | funciona | `--fontes svs`, depois `--detalhar-svs ID` para os arquivos |
| **Wikimedia Commons** | fotos e vídeos de espécies, lugares, ciência, mapas | CC BY / CC BY-SA / domínio público (crédito obrigatório) | **instável**: o servidor na nuvem às vezes leva bloqueio por excesso de acesso (erro 429). O script espera e tenta de novo | `--fontes wikimedia` |
| **iNaturalist** | só fotos → **não usar no vídeo** (o canal é só clipe); serve para conferir a aparência da espécie | CC0 / CC BY / CC BY-SA | funciona | `--tipo imagem --fontes inaturalist` |
| **Internet Archive** | filmes antigos, documentários de domínio público, material de governo | filtrado para domínio público e CC BY / BY-SA | funciona (busca fraca) | `--fontes archive`; muito material com direitos é descartado pelo script |
| NOAA Ocean Explorer / NOAA Fisheries | fundo do mar, peixes, recifes, tartarugas (o Oceano Vivo usou) | domínio público (governo dos EUA) | site abre | baixar pela página do vídeo |
| Pixabay (vídeo e música) | acervo grande | Pixabay License | **bloqueado** para robôs (proteção do site) e a API precisa de chave | só se o usuário mandar a chave ou baixar ele mesmo |
| Coverr | vídeo de estilo de vida | — | API precisa de chave | pouco útil para natureza |

## Música (sem batida, ambiente)
| Fonte | Licença | Situação |
|---|---|---|
| Incompetech (Kevin MacLeod) | CC BY 4.0 — crédito na descrição | funciona (download direto do mp3) |
| Free Music Archive (gênero Ambient) | varia por faixa; usar só CC BY / CC0 | funciona |
| ccMixter | CC, conferir cada faixa | funciona |
| Biblioteca de áudio do YouTube | livre para o YouTube | só o usuário baixa (precisa de login) |

## Regras de escolha
- Prioridade: o clipe que mostra **exatamente** o que a frase diz > qualidade de imagem > fonte.
- Resolução mínima 1080p para vídeo. Arquivo antigo/baixa resolução (NOAA, Archive) só quando é a
  única imagem real daquilo; nunca em janela pequena com tarja preta (o montador já preenche a tela).
- Conferir o local real do clipe na página antes de pôr legenda de lugar.
- Anotar crédito e licença de tudo em `descricao_youtube.txt`.
- Preferir material com `"ja_usado": false` (o script ordena assim).

## Música: volume
As faixas da Incompetech variam muito de volume (de -16 a -34 LUFS). Normalizar cada uma para -20 LUFS antes
de montar (`ffmpeg -i faixa.mp3 -af loudnorm=I=-20:TP=-2:LRA=11 -ar 48000 -ac 2 01_faixa.wav`) e descartar as
muito baixas. Faixas calmas boas: Lightless Dawn, Clean Soul, Healing, Meditation Impromptu 02, Dreamer,
Ethereal Relaxation (28 min, boa para fechar).

## Buscas que funcionaram
(Preencher a cada produção: tema → busca → fonte → observação.)
- Lençóis Maranhenses → "lencois maranhenses" / "... aerial" / "... lagoon" (Pexels, 3–4 páginas) → ~160 clipes reais.
- Areia em movimento → "sand blowing wind" (filtro sand), "sand ripples" → ótimos.
- Chuva → "rain storm clouds" (filtro rain|storm|cloud), "raindrops", "lightning storm" → bons; conferir se não há casas.
- Mangue/delta → "mangrove" (filtro mangrove), "river delta aerial" → bons.
- Guará → "scarlet ibis" (filtro scarlet), só vídeo.
- Clipes do lugar sem o nome no título: `sondar_series.py` acha o resto de cada filmagem pelo número vizinho.
- Marte → o canal não usa foto; no trecho de Marte mostrar dunas do próprio lugar.
- Satélite/órbita → Pexels "satellite orbit earth", "earth from space" (CGI, fica bom).

## Buscas que falharam (não repetir)
- "daphnia water flea" → shopping, células; "plankton microscope" → laboratório (serve só p/ "cientistas").
- "heron fishing" → garças de outros continentes; usar "great egret" + iNaturalist "Ardea cocoi".
- "palm grove" → dendê/coqueiro; para buriti usar iNaturalist "Mauritia flexuosa".
- "tropical flowers" → flores de jardim; para flora usar nomes científicos de espécies da região.
- "fish underwater lake" → peixe de aquário/recife; excluir "koi|reef|aquarium".
- "otter" → lontras em cativeiro e lontra-marinha (Pacífico); usar iNaturalist "Lontra longicaudis".
- "weaving straw handicraft" → artesãos do Nepal; conferir sempre o país.
- "goats", "oil lamp", "cassava", "old sailing ship" → resultados fora do tema.
- Wikimedia devolve mapas de distribuição para nomes de espécie: excluir "area.png|map|distribution".
