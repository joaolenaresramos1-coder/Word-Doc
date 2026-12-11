# Edição visual

## O que os vídeos de referência fazem
- 100% imagem real (vídeo de banco + algumas fotos). Sem animação, sem gráficos, sem mapas.
- Planos de ~6–11 s; o "Rios voadores" troca por **fusão** lenta, Atacama e Oceano por corte seco.
- Cor: "Rios voadores" tem tratamento de cinema (contraste, menos saturação, vinheta); os outros, natural.
- Títulos em letra serifada maiúscula, espaçada, centralizada, com um fio fino embaixo
  ("A M A Z Ô N I A", "ATACAMA", "OCEANO VIVO / A rede que sustenta a vida").
- Legenda de lugar pequena, serifada, no canto inferior esquerdo, com um fio embaixo ("Rio Negro, Amazonas").
- No Oceano Vivo, crédito da imagem em caixa escura ("Krill sob microscópio · Cordell Bank / NOAA").
- Música ambiente sempre por baixo, subindo nas pausas da narração. Mix em -13 a -16 LUFS.
- Resolução de entrega: 1280x720 (vamos entregar 1920x1080).

## Defeitos encontrados (não repetir)
1. **Repetição** (medida comparando quadros a cada 2 s):
   Atacama 35% das amostras reaparecem 30 s ou mais depois (o mesmo lagarto em 6 minutos diferentes:
   1, 12, 13, 14, 16 e 22; a mesma coruja parada ~20 s; as mesmas flores amarelas várias vezes).
   Oceano Vivo 5% (um clipe nos minutos 6, 56 e 58). Rios voadores 0%.
2. **Imagem de outro lugar**: floresta de pinheiro, vaca de raça europeia e represa estrangeira no vídeo da
   Amazônia; cachoeira em floresta de coníferas com legenda "Rio Negro, Amazonas"; ponte vermelha com
   legenda "Rio Negro"; cacto-saguaro (América do Norte) e campo verde de cardo no vídeo do Atacama.
3. **Tarjas pretas e janelas pequenas**: clipes com proporção diferente e arquivos antigos da NOAA
   mostrados pequenos no meio da tela preta.
4. **Plano parado longo demais** (coruja, lagarto) quando faltava material.

## Regras para os próximos vídeos
- Uma cena nova a cada 6–8 s; para 50 min isso dá **400–480 clipes diferentes**. Planeje a busca
  por capítulo: ~35–45 clipes por capítulo de 4–5 min.
- Nada de clipe repetido no mesmo vídeo; evitar os já usados em vídeos anteriores.
- Diversidade por capítulo: aéreo/drone, plano geral, plano médio, detalhe/macro, animal, gente, céu,
  e uma visualização científica (NASA SVS) quando a narração explica um processo invisível.
- **Sem foto nenhuma** (pedido do usuário). Quando falta vídeo de uma espécie, mostrar em vídeo o lugar onde
  ela vive (o rio, o mangue, a lagoa) enquanto a narração fala dela.
- Título até o minuto 1. Legenda de lugar só com local confirmado. Crédito pequeno no canto quando a
  licença pede (CC BY / BY-SA).
- "INSCREVA-SE" discreto na tela durante a chamada (4 s).
- Entregar em 1920x1080, 30 fps, áudio a -14 LUFS.

## Planejamento das cenas a partir da narração
1. `transcrever.py` dá o tempo de cada frase.
2. Agrupe frases em blocos de 6–8 s; para cada bloco escreva o que mostrar (objeto exato da frase).
3. `buscar_midia.py` com 2–3 buscas por bloco (inglês + nome científico); escolha o mais fiel.
4. A duração de cada cena no `edicao.json` = tempo do bloco; o montador ajusta o total à narração.
5. Pausas da narração (6–14 s entre capítulos) pedem planos amplos e bonitos (paisagem, céu, aéreo).

## Revisão visual obrigatória (antes da prévia)
`revisar_clipes.py edicao.json` gera folhas 6x5 na ordem do vídeo. Reprovar e pôr em "bloqueados":
- paisagem de outro lugar: montanhas atrás das dunas, deserto alaranjado (Saara/Namíbia), pinheiros, neve, cidade;
- carros, quadriciclos e turistas em selfie fora dos trechos de turismo;
- bichos e plantas de outra região (garça-cinzenta, arara em trecho de guará, dendê no lugar de buriti);
- maquetes 3D com fundo cinza, mapas, laboratório em excesso.
Imagens boas mas no trecho errado (ex.: aérea de uma vila na foz) vão para "reservados" e entram só nas
buscas com "usar_reservados": true. No Lençóis, ~25% dos clipes da primeira passada foram reprovados.

