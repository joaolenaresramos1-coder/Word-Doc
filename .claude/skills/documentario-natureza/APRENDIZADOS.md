# Aprendizados (atualizar a cada produção e a cada pedido do usuário)

Formato: `AAAA-MM-DD | vídeo | o que aconteceu → regra`.
Correção que aparecer duas vezes sobe para "Regras fixas" no SKILL.md.

## Pedidos do usuário
- 2026-12-11 | **Somente clipes de vídeo, nunca foto**, e clipes do próprio lugar; complemento só com clipes
  ligados ao assunto. "Você não coloca coisas que não têm nada a ver." (planejar_cenas.py agora recusa foto por
  padrão: "somente_video": true.)
- 2026-12-11 | (início) | Duração mínima de 50 minutos → roteiro de 6.500–7.500 palavras.
- 2026-12-11 | (início) | Vídeos antigos repetem muito as mesmas imagens → um clipe por vídeo, histórico entre vídeos, verificação < 3%.
- 2026-12-11 | (início) | Faltava pedido de like/inscrição/comentário → uma chamada curta e natural entre 8 e 12 min + convite para comentar no fim.
- 2026-12-11 | (início) | Entregar só a parte narrada para gerar a voz; o usuário gera a narração e devolve.
- 2026-12-11 | (início) | Depois de aprovado e baixado, apagar clipes, rascunhos e prévias; o vídeo final o usuário apaga.
- 2026-12-11 | (início) | Avisar quando não conseguir acessar algum banco (Pexels, Wikimedia...).

## Calibração da voz
- Referências: 123–145 palavras/min (Rios 125, Atacama 145, Oceano 123).
- (Registrar aqui as palavras/min reais de cada narração recebida e ajustar a meta de palavras.)
- 2026-12-11 | Lençóis Maranhenses | A voz de IA do usuário falou ~168 palavras/min e quase sem pausas (a maior com 1,3 s): 6.975 palavras deram só 41,5 min. → Meta para 50 min com essa voz: ~8.000 palavras + pausas de 8 s com música entre capítulos (montar_narracao.py). Alternativa: pedir que o usuário reduza a velocidade da voz para ~0,85.

## Bancos de imagens
- 2026-12-11 | Pexels funcionando: a chave fica nos "Network secrets" do ambiente, no cabeçalho `Authorization` SEM a palavra "Bearer" (com Bearer o Pexels responde "Invalid API key"). Não precisa de variável PEXELS_API_KEY.
- 2026-12-11 | Pexels devolve muito vídeo vertical de celular → buscar com orientation=landscape e descartar arquivo mais alto que largo.
- 2026-12-11 | Wikimedia Commons às vezes recusa o servidor na nuvem (429); esperar e tentar de novo funcionou.
- 2026-12-11 | Pixabay bloqueia robôs; Mixkit, NASA, NASA SVS, iNaturalist, Archive.org, Incompetech funcionam.
- 2026-12-11 | Mixkit: a busca só funciona por palavra-chave única em inglês (página /free-stock-video/<palavra>/).
- 2026-12-11 | Pexels tem ~160 clipes reais dos Lençóis ("lencois maranhenses", 4 páginas), mas a relevância cai rápido em buscas de espécie ("manatee" devolve foca e hipopótamo). → Usar "filtro" (regex no slug da URL, que descreve o vídeo) e várias páginas; para bichos raros, fotos do iNaturalist/Wikimedia.
- 2026-12-11 | Buscas genéricas trazem desertos de outros lugares (Austrália, Saara...) e turistas em selfie. → "excluir" (regex de lugares) e "sem_pessoas" no plano_busca.json; parágrafos de turismo levam "pessoas": true. O slug nem sempre diz que há gente: sempre fazer a revisão visual (revisar_clipes.py) e pôr os reprovados em "bloqueados".

- 2026-12-11 | Wikimedia Commons tem vídeos reais do lugar (Lençóis: 8 vídeos, 3 longos da Voz da América em
  domínio público), mas o servidor de arquivos (upload.wikimedia.org) bloqueou este servidor na nuvem com 429 por
  mais de 45 min, inclusive as versões convertidas. → Passar os links ao usuário para ele baixar e enviar.
- 2026-12-11 | A busca do Pexels é aproximada: "lencois maranhenses" também traz Ceará, Colômbia e França, e
  "barreirinhas" traz cidades da Bahia. Clipe "do local" só com o nome do lugar no slug ou da mesma filmagem de
  quem filmou o lugar (conferida nas miniaturas). Ver "LOCRX" no gera_plano_busca.py da produção dos Lençóis.
- 2026-12-11 | NASA SVS: o vídeo "Web" do SVS 15107 (Lençóis) tem só 4 s; o longo é o "Hyperwall" (5760 px).
- 2026-12-11 | Lençóis: varrendo 22 buscas x 5 páginas no Pexels, só existem ~48 clipes comprovadamente do lugar
  (~20 min de imagem). Archive.org só tem TV e cópias do YouTube (sem licença livre); Coverr/Videvo/Mixkit nada.
  Pixabay: a API aceita a chave só na URL, e o formulário seguro de credenciais só injeta cabeçalho → não dá para usar
  sem expor a chave. → Cortar cada clipe local em vários trechos (scripts/pedacos_locais.py) e pedir ao usuário os
  vídeos do Commons logo no início da produção, antes de gravar a narração.
- 2026-12-12 | Pexels: Victor Silva publicou as mesmas filmagens dos Lençóis duas vezes (séries 32961xxx e 34786xxx:
  32961626=34786820, 32961639=34786828, 32961640=34786826, 32961629=34786883). O vídeo final saiu com o mesmo plano
  duas vezes e checar_repeticao.py reprovou (12,8%, mas a maior parte era falso alarme de tela preta e areia lisa).
  → scripts/achar_duplicatas.py antes de renderizar; checar_repeticao.py agora ignora quadros escuros e sem detalhe.
- 2026-12-12 | A vinheta da gradação ("natural") escurece os cantos de todo quadro e enganava o checar_repeticao.py
  (11% de "repetição" entre planos diferentes). → O hash agora usa só o centro (70%) do quadro. Trechos seguidos de um
  voo de drone lento (pessoa sozinha na areia lisa) saem iguais: bloquear o trecho exato ("pexels:ID#1").
- 2026-12-11 | Buscas "neutras" que mais trazem OUTRO lugar (não usar quando a regra é só do local): "desert lagoon",
  "sand dunes sky/drone", "white sand dunes aerial", "turquoise lagoon" (Mediterrâneo), "crystal clear water" e
  "underwater sand" (recife, pedras, piscina), "waves crashing shore" (costões de pedra), "dune vegetation" (cercas,
  dunas da Europa), "coastal shrubs", "river aerial" (montanhas). Areia dourada/laranja = Saara: bloquear.
  As mais seguras: nuvens/chuva ("rain storm clouds", "cumulus clouds timelapse", "storm clouds over sea"),
  "ocean waves", "sea foam waves", "water surface sunlight" — mesmo assim olhar se aparece montanha, cidade ou píer.

## Escrita do roteiro
- 2026-12-11 | Lençóis Maranhenses | O primeiro rascunho com 13 capítulos deu só ~5.000 palavras (35–41 min). Para 50 min foram precisos 18 capítulos (~7.000 palavras). → Planejar desde o início 16–18 capítulos de 350–450 palavras, e não 10–13.
- 2026-12-11 | Lençóis Maranhenses | Bons capítulos extras com fatos verificáveis: o material visto de perto (o grão de quartzo), um dia completo no lugar, a ligação com outro planeta (dunas de Marte), as plantas pioneiras, o lugar visto por satélite (Landsat/NASA), espécies ameaçadas uma a uma.
- 2026-12-11 | Lençóis Maranhenses | Quando as fontes discordam (chuva 1.200–2.000 mm; dunas 20–40 m; área), usar faixa ("entre... e...") ou o valor mais conservador, e citar quem mediu ("segundo a NASA").

## Produções
(Preencher: data | título | minutos | palavras | clipes | % repetição | resultado/feedback.)
- 2026-12-11 | Lençóis Maranhenses | roteiro entregue: 6.975 palavras, 18 capítulos, CTA ~10–11 min.
- 2026-12-11 | Lençóis Maranhenses | narração de 44,5 min; o usuário preferiu não gravar os 2 complementos → pausas
  de 30 s entre capítulos (só imagem e música) levaram a 50,5 min. 337 cenas de 10 s: 21% clipes do local (91 trechos
  de 48 clipes), 3% satélite NASA, o resto céu/chuva/mar revisado em 6 rodadas (~150 clipes bloqueados).
- 2026-12-12 | Lençóis Maranhenses | final 1080p de 51,1 min, 3,7 GB, repetição 2,9% (aprovado na checagem; o que
  sobrou são planos diferentes de areia branca que se parecem). 158 cinegrafistas do Pexels nos créditos.
  O envio ao usuário recusou o arquivo inteiro (limite de 500 MiB, numa outra tentativa 400 MiB) → `dividir_para_envio.py`.
