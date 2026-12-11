#!/usr/bin/env python3
"""Busca vídeos e imagens livres em vários bancos ao mesmo tempo.

Uso:
  python3 buscar_midia.py "amazon river aerial" --tipo video --max 15 --saida candidatos.json
  python3 buscar_midia.py "Inia geoffrensis" --tipo imagem --fontes inaturalist,wikimedia

Fontes (ordem de preferência para vídeo de natureza):
  pexels      precisa de chave (PEXELS_API_KEY ou credencial salva no ambiente)
  mixkit      grátis, sem chave, busca fraca (por palavra-chave do site)
  nasa        NASA Image and Video Library (domínio público)
  svs         NASA Scientific Visualization Studio (globo, satélite, clima)
  archive     Internet Archive, só itens de domínio público / CC
  wikimedia   Wikimedia Commons (pode responder 429 em servidores na nuvem)
  inaturalist fotos de espécies com licença CC (imagem)

Cada candidato sai com: fonte, id, titulo, url (arquivo), pagina, largura, altura,
duracao, licenca, autor, credito (texto pronto para a legenda de crédito).
O script também marca "ja_usado": true quando o id está em historico_clipes.json,
para o editor preferir material novo a cada vídeo.
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request

UA = "DocumentarioNatureza/1.0 (ferramenta educacional de pesquisa de imagens)"
AQUI = os.path.dirname(os.path.abspath(__file__))
HISTORICO = os.path.join(AQUI, "..", "historico_clipes.json")


def get(url, headers=None, tentativas=3, como_json=True):
    h = {"User-Agent": UA}
    h.update(headers or {})
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=30) as r:
                dado = r.read()
                return json.loads(dado) if como_json else dado.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tentativas - 1:
                time.sleep(int(e.headers.get("retry-after", "10")) + 2)
                continue
            raise
    return None


def historico():
    try:
        return json.load(open(HISTORICO))
    except Exception:
        return {}


# ---------------------------------------------------------------- fontes
def pexels_video(v):
    """Converte um vídeo da API do Pexels no formato comum; None se não houver arquivo horizontal >= 1280."""
    # só horizontal (16:9); prefere o arquivo mais perto de 1920 de largura, sem ficar abaixo de 1280
    arqs = [f for f in v["video_files"] if f.get("width") and f.get("height") and f["file_type"] == "video/mp4"
            and f["width"] > f["height"] and f["width"] >= 1280]
    arqs.sort(key=lambda f: (f["width"] < 1920, abs(f["width"] - 1920)))
    if not arqs:
        return None
    f = arqs[0]
    return dict(fonte="pexels", id=f"pexels:{v['id']}", titulo=v.get("url", "").rstrip("/").split("/")[-1],
                url=f["link"], pagina=v["url"], largura=f["width"], altura=f["height"],
                duracao=v.get("duration"), licenca="Pexels License", autor=v["user"]["name"],
                credito=f"{v['user']['name']} / Pexels", thumb=v.get("image"), autor_id=v["user"].get("id"))


def pexels_por_id(vid):
    """Busca um vídeo do Pexels pelo número (None se não existir). Útil para achar o resto de uma filmagem:
    quem sobe vários clipes de um lugar de uma vez recebe números seguidos."""
    key = os.environ.get("PEXELS_API_KEY", "")
    h = {"Authorization": key} if key else {}
    try:
        return pexels_video(get(f"https://api.pexels.com/videos/videos/{vid}", h))
    except Exception:
        return None


def pexels(q, tipo, n, pagina=1):
    key = os.environ.get("PEXELS_API_KEY", "")
    h = {"Authorization": key} if key else {}  # sem chave local, o proxy do ambiente injeta a credencial salva
    if tipo == "video":
        d = get(f"https://api.pexels.com/videos/search?query={urllib.parse.quote(q)}&per_page={n}&page={pagina}&orientation=landscape&size=medium", h)
        return [x for x in (pexels_video(v) for v in d.get("videos", [])) if x]
    d = get(f"https://api.pexels.com/v1/search?query={urllib.parse.quote(q)}&per_page={n}&page={pagina}&orientation=landscape", h)
    return [dict(fonte="pexels", id=f"pexels-foto:{p['id']}", titulo=p.get("alt", ""), url=p["src"]["original"],
                 pagina=p["url"], largura=p["width"], altura=p["height"], duracao=None, licenca="Pexels License",
                 autor=p["photographer"], credito=f"{p['photographer']} / Pexels") for p in d.get("photos", [])]


def mixkit(q, tipo, n):
    if tipo != "video":
        return []
    # O Mixkit só tem páginas por palavra-chave (em inglês): "waterfall", "rainforest", "desert".
    slug_busca = re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")
    try:
        html = get(f"https://mixkit.co/free-stock-video/{slug_busca}/", como_json=False)
    except urllib.error.HTTPError:
        html = get(f"https://mixkit.co/free-stock-video/{slug_busca.split('-')[-1]}/", como_json=False)
    out, vistos = [], set()
    for m in re.finditer(r'href="/free-stock-video/([a-z0-9-]+)-(\d+)/"', html):
        slug, vid = m.group(1), m.group(2)
        if vid in vistos:
            continue
        vistos.add(vid)
        pagina = f"https://mixkit.co/free-stock-video/{slug}-{vid}/"
        url = mixkit_arquivo(vid, pagina)
        if not url:
            continue
        out.append(dict(fonte="mixkit", id=f"mixkit:{vid}", titulo=slug.replace("-", " "), url=url,
                        pagina=pagina, largura=None, altura=None,
                        duracao=None, licenca="Mixkit Free License", autor="Mixkit", credito="Mixkit"))
        if len(out) >= n:
            break
    return out


def existe(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-10"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status in (200, 206)
    except Exception:
        return False


def mixkit_arquivo(vid, pagina):
    """Acha o mp4 do clipe na página dele e tenta a versão 1080p, depois 720p."""
    html = get(pagina, como_json=False)
    m = re.search(rf'https://assets\.mixkit\.co/(?:videos/{vid}/{vid}-|active_storage/video_items/{vid}/\d+/{vid}-video-)\d+\.mp4', html)
    if not m:
        return None
    for r in ("1080", "720"):
        u = re.sub(r"-(\d+)\.mp4$", f"-{r}.mp4", m.group(0))
        if existe(u):
            return u
    return m.group(0)


def nasa(q, tipo, n):
    mt = "video" if tipo == "video" else "image"
    d = get(f"https://images-api.nasa.gov/search?q={urllib.parse.quote(q)}&media_type={mt}&page_size={n}")
    out = []
    for it in d["collection"]["items"][:n]:
        meta = it["data"][0]
        nid = meta["nasa_id"]
        try:
            arqs = [a["href"] for a in get(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nid)}")["collection"]["items"]]
        except Exception:
            continue
        ext = ".mp4" if mt == "video" else ".jpg"
        cand = [a for a in arqs if a.lower().endswith(ext)]
        pref = [a for a in cand if "~orig" in a] or [a for a in cand if "~large" in a] or cand
        if not pref:
            continue
        out.append(dict(fonte="nasa", id=f"nasa:{nid}", titulo=meta.get("title", ""), url=pref[0].replace("http://", "https://"),
                        pagina=f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", largura=None, altura=None,
                        duracao=None, licenca="Domínio público (NASA)", autor=meta.get("center", "NASA"), credito="NASA"))
    return out


def svs(q, tipo, n):
    d = get(f"https://svs.gsfc.nasa.gov/api/search/?search={urllib.parse.quote(q)}&limit={n}")
    out = []
    for r in d.get("results", [])[:n]:
        out.append(dict(fonte="svs", id=f"svs:{r['id']}", titulo=r.get("title", ""), url=None,
                        pagina=r.get("url") or f"https://svs.gsfc.nasa.gov/{r['id']}", largura=None, altura=None,
                        duracao=None, licenca="Domínio público (NASA SVS) – conferir crédito na página",
                        autor="NASA Scientific Visualization Studio", credito="NASA/SVS",
                        obs="Abrir a página: os arquivos de vídeo ficam em media_groups (use --detalhar-svs ID)."))
    return out


def svs_arquivos(svs_id):
    d = get(f"https://svs.gsfc.nasa.gov/api/{svs_id}")
    arqs = []
    for g in d.get("media_groups", []):
        for it in g.get("items", []):
            inst = it.get("instance") or {}
            u = inst.get("url", "")
            if u.endswith((".mp4", ".mov", ".webm", ".jpg", ".png", ".tif")):
                arqs.append(dict(url=u, largura=inst.get("width"), altura=inst.get("height")))
    return arqs


def archive(q, tipo, n):
    mt = "movies" if tipo == "video" else "image"
    # O Archive tem muita gravação de TV com direitos autorais: só aceitamos domínio público, CC BY e CC BY-SA.
    qq = f"{q} AND mediatype:{mt} AND licenseurl:*"
    d = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        {"q": qq, "fl[]": ["identifier", "title", "licenseurl", "creator"], "rows": n * 4, "output": "json"}, doseq=True))
    out = []
    for doc in d["response"]["docs"]:
        lic = doc.get("licenseurl", "")
        if not re.search(r"publicdomain|/licenses/by/|/licenses/by-sa/", lic):
            continue
        ident = doc["identifier"]
        out.append(dict(fonte="archive", id=f"archive:{ident}", titulo=doc.get("title", ""), url=None,
                        pagina=f"https://archive.org/details/{ident}", largura=None, altura=None, duracao=None,
                        licenca=lic, autor=str(doc.get("creator", "")),
                        credito=f"{doc.get('creator', 'Internet Archive')} / Internet Archive",
                        obs="Arquivos em https://archive.org/metadata/" + ident))
        if len(out) >= n:
            break
    return out


def wikimedia(q, tipo, n):
    filtro = "filetype:video" if tipo == "video" else "filetype:bitmap"
    d = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": f"{q} {filtro}", "gsrnamespace": 6, "gsrlimit": n,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiextmetadatafilter": "LicenseShortName|Artist", "format": "json"}))
    out = []
    for p in (d or {}).get("query", {}).get("pages", {}).values():
        ii = p["imageinfo"][0]
        m = ii.get("extmetadata", {})
        autor = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()
        lic = m.get("LicenseShortName", {}).get("value", "")
        out.append(dict(fonte="wikimedia", id=f"wikimedia:{p['title']}", titulo=p["title"], url=ii["url"],
                        pagina=ii.get("descriptionurl"), largura=ii.get("width"), altura=ii.get("height"),
                        duracao=ii.get("duration"), licenca=lic, autor=autor,
                        credito=f"{autor} / Wikimedia Commons ({lic})"))
    return out


def inaturalist(q, tipo, n):
    if tipo not in ("imagem", "foto"):
        return []
    d = get("https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode({
        "taxon_name": q, "photos": "true", "quality_grade": "research", "photo_license": "cc0,cc-by,cc-by-sa",
        "order_by": "votes", "per_page": n}))
    out = []
    for o in d.get("results", []):
        for ph in o.get("photos", [])[:1]:
            out.append(dict(fonte="inaturalist", id=f"inat:{ph['id']}", titulo=o.get("species_guess", q),
                            url=ph["url"].replace("square", "original"), pagina=o.get("uri"), largura=None, altura=None,
                            duracao=None, licenca=ph.get("license_code"), autor=ph.get("attribution", ""),
                            credito=f"{ph.get('attribution', '')} / iNaturalist"))
    return out


FONTES = dict(pexels=pexels, mixkit=mixkit, nasa=nasa, svs=svs, archive=archive, wikimedia=wikimedia,
              inaturalist=inaturalist)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("busca", nargs="?")
    ap.add_argument("--tipo", choices=["video", "imagem"], default="video")
    ap.add_argument("--fontes", default="pexels,mixkit,nasa,archive,wikimedia,inaturalist")
    ap.add_argument("--max", type=int, default=10)
    ap.add_argument("--saida")
    ap.add_argument("--detalhar-svs", metavar="ID")
    a = ap.parse_args()
    if a.detalhar_svs:
        print(json.dumps(svs_arquivos(a.detalhar_svs), ensure_ascii=False, indent=1))
        return
    hist = historico()
    todos, relatorio = [], {}
    for nome in a.fontes.split(","):
        try:
            r = FONTES[nome](a.busca, a.tipo, a.max)
            relatorio[nome] = f"{len(r)} resultados"
        except Exception as e:
            r = []
            relatorio[nome] = f"FALHOU: {e}"
        for c in r:
            c["ja_usado"] = c["id"] in hist
        todos += r
    todos.sort(key=lambda c: c["ja_usado"])  # material inédito primeiro
    print(json.dumps(relatorio, ensure_ascii=False), file=sys.stderr)
    txt = json.dumps(todos, ensure_ascii=False, indent=1)
    if a.saida:
        open(a.saida, "w").write(txt)
        print(f"{len(todos)} candidatos -> {a.saida}", file=sys.stderr)
    else:
        print(txt)


if __name__ == "__main__":
    main()
