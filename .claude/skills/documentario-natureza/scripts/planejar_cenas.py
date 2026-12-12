#!/usr/bin/env python3
"""Transforma roteiro + narração transcrita + plano de buscas em edicao.json, baixando os clipes.

Uso:
  python3 planejar_cenas.py producao/<slug>/plano_busca.json [--sem-baixar]

plano_busca.json (caminhos relativos à pasta do arquivo):
{
  "roteiro": "roteiro_final.txt",                 # parágrafos separados por linha em branco
  "frases": "audio/narracao_final.frases.json",   # saída do transcrever.py
  "narracao": "audio/narracao_final.wav",
  "segundos_por_cena": 7,
  "reserva": ["lencois maranhenses"],              # buscas usadas quando as do parágrafo se esgotam (as de arquivo
                                                   # local primeiro; as demais se revezam a cada cena)
  "bloqueados": ["pexels:123"],                    # ids reprovados na revisão visual
  "reservados": "10727(07|08|19|2)",               # clipes guardados p/ buscas com "usar_reservados": true
  "excluir": "sahara|camel|dubai|australia",       # regex: descarta clipes cujo título/slug denuncia outro lugar
  "sem_pessoas": "\\b(man|woman|girl|boy|people|person|tourist|selfie|couple)\\b",  # salvo parágrafos com "pessoas": true
  "base_edicao": { ...campos do edicao.json: saida, musicas, titulo, textos, grade, fusao... },
  "paragrafos": [
     {"inicio": "Antes de o sol nascer", "buscas": ["sand blowing beach", "lencois maranhenses dunes"],
      "fontes": "pexels,mixkit", "tipo": "video", "paginas": 2, "filtro": "dune|sand",
      "legenda": "Lençóis Maranhenses"},
     {"inicio": "O guará", "buscas": [{"q": "Eudocimus ruber", "fontes": "inaturalist,wikimedia", "tipo": "foto"}]},
     ...
  ]
}
Cada parágrafo do roteiro é achado pelo começo do texto ("inicio"). Parágrafos sem entrada herdam as
buscas do anterior. O número de cenas de um parágrafo = duração falada / segundos_por_cena.
Cada clipe é usado uma vez só (id único) e se evita o que está em historico_clipes.json.
Uma busca pode ser texto ou objeto com q/fontes/tipo/filtro/paginas. "filtro" é uma regex (sem acentos,
minúsculas) aplicada ao título + URL do clipe: no Pexels o slug descreve o vídeo, então filtrar por palavras
do slug elimina resultados fora do tema.
Buscas ficam em cache (cache_buscas.json) para não gastar a cota das APIs ao rodar de novo.
"""
import json, math, os, re, subprocess, sys, unicodedata, difflib

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import buscar_midia as bm  # noqa: E402

BASE = "."


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", w)


def tempos_das_palavras(frases):
    """Aproxima o tempo de cada palavra distribuindo a frase pelo número de letras."""
    palavras = []
    for f in frases:
        ws = f["texto"].split()
        tot = sum(len(w) for w in ws) or 1
        t, d = f["inicio"], f["fim"] - f["inicio"]
        for w in ws:
            palavras.append((norm(w), t))
            t += d * len(w) / tot
    return palavras


def alinhar(paragrafos, frases):
    """Devolve o tempo de início de cada parágrafo, alinhando as palavras do roteiro às da transcrição."""
    ap = tempos_das_palavras(frases)
    a_words = [w for w, _ in ap]
    r_words, inicio_par = [], []
    for p in paragrafos:
        inicio_par.append(len(r_words))
        r_words += [norm(w) for w in p.split()]
    sm = difflib.SequenceMatcher(None, r_words, a_words, autojunk=False)
    mapa = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            mapa[blk.a + k] = blk.b + k
    tempos = []
    for i in inicio_par:
        j = next((mapa[x] for x in range(i, min(i + 40, len(r_words))) if x in mapa), None)
        if j is None:
            tempos.append(None)
        else:
            # recua o deslocamento entre a 1ª palavra do parágrafo e a 1ª palavra casada
            tempos.append(ap[j][1])
    # preenche falhas por interpolação
    for k, t in enumerate(tempos):
        if t is None:
            prev = next((tempos[x] for x in range(k - 1, -1, -1) if tempos[x] is not None), 0.0)
            tempos[k] = prev + 0.5
    return tempos


def buscar(cache, q, fontes, tipo, paginas=1, filtro=None):
    chave = f"{tipo}|{fontes}|{q}|{paginas}|{filtro}"
    if chave not in cache:
        res = []
        for f in fontes.split(","):
            try:
                if f == "arquivo":  # lista pronta de candidatos (ex.: clipes_locais.json da sonda de séries)
                    res += json.load(open(os.path.join(BASE, q)))
                elif f == "pexels":
                    for pg in range(1, paginas + 1):
                        r = bm.pexels(q, tipo, 80, pg)
                        res += r
                        if len(r) < 80:
                            break
                else:
                    res += bm.FONTES[f](q, tipo, 12)
            except Exception as e:
                print(f"   aviso: {f} falhou em '{q}': {e}", file=sys.stderr)
        if filtro:  # mantém só candidatos cujo título/página contém o padrão (regex, sem acento)
            rx = re.compile(filtro)
            res = [c for c in res if rx.search(norm_url((c.get("titulo") or "") + " " + (c.get("pagina") or "")))]
        cache[chave] = res
    return cache[chave]


def norm_url(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def baixar(url, destino):
    if os.path.exists(destino) and os.path.getsize(destino) > 10000:
        return True
    parcial = destino + ".part"  # baixa em arquivo temporário: um download interrompido nunca passa por completo
    r = subprocess.run(["curl", "-sL", "--max-time", "300", "-A", bm.UA, "-o", parcial, url])
    ok = r.returncode == 0 and os.path.exists(parcial) and os.path.getsize(parcial) > 10000
    if ok:
        os.replace(parcial, destino)
    elif os.path.exists(parcial):
        os.remove(parcial)
    return ok


def duracao_midia(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def main():
    plano_path = os.path.abspath(sys.argv[1])
    sem_baixar = "--sem-baixar" in sys.argv
    base = os.path.dirname(plano_path)
    global BASE
    BASE = base
    P = lambda x: x if os.path.isabs(x) else os.path.join(base, x)
    plano = json.load(open(plano_path))
    texto = open(P(plano["roteiro"])).read()
    pars = [p.strip() for p in texto.split("\n\n") if p.strip()]
    frases = json.load(open(P(plano["frases"])))
    t_ini = alinhar(pars, frases)
    fim_total = frases[-1]["fim"]
    seg = plano.get("segundos_por_cena", 7)

    # associa cada parágrafo à entrada do plano (pelo começo do texto); sem entrada, herda a anterior
    entradas = plano["paragrafos"]
    atual = None
    regras = []
    for p in pars:
        cands = [e for e in entradas if norm(p).startswith(norm(e["inicio"]))]
        e = max(cands, key=lambda e: len(norm(e["inicio"]))) if cands else None  # o começo mais longo vence
        if e:
            atual = e
        regras.append(atual)
    faltam = [p[:50] for p, r in zip(pars, regras) if r is None]
    if faltam:
        raise SystemExit(f"Parágrafos sem plano no começo do roteiro: {faltam[:3]}")

    cache_path = P("cache_buscas.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    hist = bm.historico()
    bloqueados = set(plano.get("bloqueados", []))  # ids reprovados na revisão visual
    # regex de lugares/bichos que denunciam imagem fora do lugar (ex.: "sahara|camel|australia")
    excluir = re.compile(plano["excluir"]) if plano.get("excluir") else None
    # regex de pessoas em primeiro plano; vale para todo parágrafo que não tenha "pessoas": true
    sem_pessoas = re.compile(plano["sem_pessoas"]) if plano.get("sem_pessoas") else None
    somente_video = plano.get("somente_video", True)  # o canal usa só clipes de vídeo, nunca foto
    # regex de clipes guardados para um trecho certo (ex.: imagens de uma vila); só buscas com "usar_reservados": true
    reservados = re.compile(plano["reservados"]) if plano.get("reservados") else None
    usados = set()
    os.makedirs(P("midia"), exist_ok=True)
    cenas = []
    creditos = {}
    cursor = {}  # posição de leitura em cada lista de resultados
    for k, p in enumerate(pars):
        ini = t_ini[k]
        fim = t_ini[k + 1] if k + 1 < len(pars) else fim_total + plano.get("base_edicao", {}).get("cauda", 8)
        dur = max(1.0, fim - ini) if k > 0 else max(1.0, fim)  # 1º parágrafo cobre também o silêncio inicial
        r = regras[k]
        n = max(1, round(dur / seg))
        # cada busca pode ser texto ou {"q":..., "fontes":..., "tipo":..., "filtro":..., "paginas":...}
        buscas = [b if isinstance(b, dict) else {"q": b} for b in r["buscas"]]
        reserva = [b if isinstance(b, dict) else {"q": b} for b in plano.get("reserva", [])]
        for c in range(n):
            escolhido = None
            # reserva: buscas de arquivo local primeiro; as outras giram a cada cena para não repetir o mesmo tema
            fixa = [x for x in reserva if x.get("fontes") == "arquivo"]
            gira = [x for x in reserva if x.get("fontes") != "arquivo"]
            g = (k + c) % len(gira) if gira else 0
            ordem = [buscas[(c + i) % len(buscas)] for i in range(len(buscas))] + fixa + gira[g:] + gira[:g]
            for b in ordem:
                q = b["q"]
                fontes = b.get("fontes", r.get("fontes", "pexels"))
                tipo = b.get("tipo", r.get("tipo", "video"))
                tipo = "imagem" if tipo in ("foto", "imagem", "image") else "video"
                if somente_video and tipo != "video":
                    continue
                pags = b.get("paginas", r.get("paginas", 1))
                filtro = b.get("filtro", r.get("filtro"))
                lista = buscar(cache, q, fontes, tipo, pags, filtro)
                chave = f"{tipo}|{fontes}|{q}|{pags}|{filtro}"
                pos = cursor.get(chave, 0)
                while pos < len(lista):
                    cand = lista[pos]
                    pos += 1
                    if cand["id"] in usados or cand["id"] in hist or cand["id"] in bloqueados or cand["id"].split("#")[0] in bloqueados \
                            or not (cand.get("url") or cand.get("arquivo_local")):
                        continue
                    desc = norm_url((cand.get("titulo") or "") + " " + (cand.get("pagina") or ""))
                    if excluir and excluir.search(desc):
                        continue
                    if sem_pessoas and not r.get("pessoas") and sem_pessoas.search(desc):
                        continue
                    if reservados and not b.get("usar_reservados") and reservados.search(desc):
                        continue
                    if tipo == "video" and cand.get("duracao") and cand["duracao"] < 4:
                        continue
                    # curto demais para a cena: o montador só desacelera até 1,6x e depois repetiria o clipe
                    if tipo == "video" and cand.get("duracao") and \
                            (cand["duracao"] - cand.get("inicio", 1.0)) * 1.6 < dur / n:
                        continue
                    if cand.get("arquivo_local"):  # plano de um vídeo já baixado (ex.: Commons cortado em planos)
                        escolhido = (cand, cand["arquivo_local"])
                        break
                    ext = ".mp4" if tipo == "video" else os.path.splitext(cand["url"].split("?")[0])[1] or ".jpg"
                    nome = re.sub(r"[^A-Za-z0-9_-]", "_", cand["id"])[:80] + ext
                    destino = P(os.path.join("midia", nome))
                    if not sem_baixar and not baixar(cand["url"], destino):
                        continue
                    if tipo == "video" and not sem_baixar and duracao_midia(destino) < 3:
                        continue
                    escolhido = (cand, os.path.join("midia", nome))
                    break
                cursor[chave] = pos
                if escolhido:
                    break
            if not escolhido:
                print(f"   SEM CLIPE NOVO para o parágrafo {k+1}: {[b['q'] for b in buscas]}", file=sys.stderr)
                if cenas:  # estende a cena anterior para não perder o sincronismo
                    cenas[-1]["duracao"] = round(cenas[-1]["duracao"] + dur / n, 2)
                continue
            cand, arq = escolhido
            usados.add(cand["id"])
            cena = {"arquivo": arq, "id": cand["id"], "duracao": round(dur / n, 2),
                    "inicio_no_clipe": cand.get("inicio", 1.0),
                    "fonte": cand["fonte"], "busca": q}
            if c == 0 and r.get("legenda") and r.get("_legenda_usada") is None:
                cena["legenda"] = r["legenda"]
                r["_legenda_usada"] = True
            if cand.get("licenca", "").lower().startswith(("cc", "cc-")) or cand["fonte"] in ("wikimedia", "inaturalist"):
                cena["credito"] = cand.get("credito", "")
            cenas.append(cena)
            creditos.setdefault(cand["fonte"], set()).add(cand.get("credito", ""))
        json.dump(cache, open(cache_path, "w"), ensure_ascii=False)
        print(f"par {k+1:3d}/{len(pars)}  {ini/60:5.1f} min  {dur:5.1f}s  {n} cena(s)  [{len(usados)} clipes]", flush=True)

    edicao = dict(plano.get("base_edicao", {}))
    edicao["narracao"] = plano["narracao"]
    edicao["cenas"] = cenas
    json.dump(edicao, open(P("edicao.json"), "w"), ensure_ascii=False, indent=1)
    with open(P("creditos_imagens.txt"), "w") as f:
        for fonte, cs in sorted(creditos.items()):
            f.write(f"{fonte}: " + "; ".join(sorted(x for x in cs if x)) + "\n")
    porfonte = {}
    for c in cenas:
        porfonte[c["fonte"]] = porfonte.get(c["fonte"], 0) + 1
    print(f"OK: {len(cenas)} cenas, {len(usados)} clipes únicos, por fonte: {porfonte}")


if __name__ == "__main__":
    main()
