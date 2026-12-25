#!/usr/bin/env python3
"""Gera packs-src/aventuras e assets/ dos desafios. Rodar da raiz do módulo:
python scripts/dev/make_aventuras.py <livro.pdf> <mapas.zip> <pasta-do-sistema>
Requer pdfplumber, pillow, numpy, scipy, opencv, poppler e Node."""
import sys, os, re, io, json, copy, glob, hashlib, subprocess, tempfile, zipfile
from pathlib import Path
import unicodedata, pymupdf
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy import ndimage

PDF, MAPS, SYS = map(os.path.abspath, sys.argv[1:4])
DEV = Path(__file__).resolve().parent; ROOT = DEV.parent.parent; sys.path.insert(0, str(DEV))
import blocos, fichas_pdf as F, efeitos, ajustes
Image.MAX_IMAGE_PIXELS = None
MOD = 'libertacao-de-valkaria-t20'; TITLE = 'A Libertação de Valkaria'

STARTS = [57, 62, 69, 75, 80, 87, 93, 98, 104, 110, 116, 123, 132, 138, 144, 149, 156, 162, 168, 175, 182]
NOMES = ['Allihanna', 'Ragnar', 'Glórienn', 'Lena', 'Hyninn', 'Marah', 'Tenebra', 'Azgher', 'Tauron', 'Tanna-Toh',
         'Lin-Wu', 'Wynna', 'Oceano', 'Thyatis', 'Sszzaas', 'Keenn', 'Megalokk', 'Nimb', 'Khalmyr', 'Valkaria']
MAPA = {'Allihanna': 'Alihanna', 'Hyninn': 'Hynnin'}   # grafia dos arquivos do zip
RENOMEIA = {'O Druida Defensor Fallandi': 'Fallandi', 'Sharindhallehrannas, Guardiã de Glórienn': 'Sharin, Guardiã de Glórienn'}
FORA = {'Oficina Mágica'}                               # desafio de cenário, não é criatura
# (arte, criatura, centro x, centro y, lado) em frações da imagem; arte = índice de imagem na página
TOKENS = {
 1: [(61, 631, 'Urso Protetor', (60, 10, 240, 190)), (61, 631, 'Fallandi', (215, 110, 385, 280)), (61, 631, 'Serval', (385, 350, 565, 530))],
 2: [(66, 765, 'Rornagar, o Conquistador Esquecido', (125, 60, 305, 240))],
 3: [(74, 482, 'Sharin, Guardiã de Glórienn', (175, 110, 320, 255))],
}
CABECAS = {  # (página, largura da arte): criatura, cx, cy, lado
 (78, 531): [('Tandan, Guardião de Lena', .42, .35, .38)],
 (102, 500): [('Al-khab, o Guardião de Azgher', .47, .66, .34)],
 (108, 567): [('Aspecto da Divina Serpente', .27, .13, .45)],
 (109, 612): [('Potentius, o Guardião de Tauron', .47, .17, .30)],
 (112, 510): [('Thwor Khoshkothruk', .53, .52, .34)],
 (131, 570): [('Darkazimm, o Dabbus Aprisionado', .55, .40, .36)],
 (137, 618): [('Coriphena', .75, .42, .42)],
 (143, 409): [('Reyjane, a Fênix Guardiã', .50, .19, .48)],
 (151, 538): [('Harkash', .50, .18, .42)],
 (155, 626): [('Turukuto Desu, Guardião de Keenn', .50, .21, .34)],
 (158, 434): [('Rei-tirano Primordial', .32, .17, .45)],
 (161, 565): [('Vorakking, o Grande Glutão', .26, .22, .45)],
 (167, 452): [('Hit, a Guardiã de Nimb', .57, .27, .34)],
 (173, 439): [('Karlya', .44, .10, .34), ('Thomar Steelwill', .49, .29, .34)]}
IGNORAR_ARTE = {(112, 443)}

def slug(n): return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', n.lower()).encode('ascii', 'ignore').decode()).strip('-')

def sid(s):
    a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    n = int(hashlib.sha256(('libvalk:av:' + s).encode()).hexdigest(), 16); out = ''
    for _ in range(16):
        n, r = divmod(n, 62); out += a[r]
    return out

STATS = {"coreVersion": "14.369", "systemId": "tormenta20", "systemVersion": "1.6.7"}

# ---------- blocos ----------
def blocos_do(n):
    a, b = STARTS[n - 1], (STARTS[n] - 1 if n < 20 else 181)
    res = []
    for c in F.fichas(PDF, a, b):
        nome = RENOMEIA.get(c['nome'], c['nome'])
        if nome in FORA: continue
        nd = c['nd'].upper()
        txt = '\n'.join([f"{nome}    ND {'20' if nd == 'S' else nd}"] + c['linhas'])
        txt = re.sub(r'(?<=[a-zà-ú])-\n\s*(?=[a-zà-ú])', '', txt)
        txt = re.sub(r'\b(For|Des|Con|Int|Sab|Car) [–—-](?=,|\s|$)', r'\1 0', txt)
        res.append({'name': nome, 'nd': '20' if nd == 'S' else nd, 'S': nd == 'S', 'text': txt, 'ficha': c, 'token': None})
    return res

def fichas(n, blocos_):
    with tempfile.TemporaryDirectory() as t:
        b, a = f'{t}/b.json', f'{t}/a.json'
        json.dump([{k: v for k, v in x.items() if k != 'ficha'} for x in blocos_], open(b, 'w'), ensure_ascii=False)
        r = subprocess.run(['node', 'build.mjs', b, a, str(n)], cwd=DEV / 'statblock-harness',
                           env={**os.environ, 'T20_SYS': SYS}, capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stderr[-3000:])
        print(r.stdout)
        return json.load(open(a))

AMEACAS = {}
for f in glob.glob(f'{SYS}/src/packs/ameacas/**/*.json', recursive=True):
    j = json.load(open(f, encoding='utf-8'))
    if j.get('type') == 'npc': AMEACAS.setdefault(j['name'].lower(), j)

# ---------- habilidades ----------
EXEC = {'padrão': 'standard', 'movimento': 'move', 'completa': 'full', 'livre': 'free', 'reação': 'reaction'}

def habilidades(c, nome):
    res = []
    for cab, corpo in F.habilidades(c):
        m = re.match(r'^(.*?)\s*(?:\(([^)]*)\))?$', cab)
        h, par = m.group(1), m.group(2) or ''
        ex = EXEC.get(par.split(',')[0].strip().lower(), '')
        custo = re.search(r'(\d+) PM', par); pm = int(custo.group(1)) if custo else 0
        res.append({"name": h, "type": "poder", "img": "systems/tormenta20/icons/poderes/combate.webp",
                    "effects": efeitos.de(nome, h, pm), "folder": None, "sort": 0, "flags": {}, "ownership": {"default": 0},
                    "system": {"description": {"value": f"<p>{corpo}</p>", "unidentified": ""}, "tipo": "ability", "subtipo": "",
                               "ativacao": {"custo": pm, "condicao": "", "execucao": ex, "qtd": "", "special": ""}, "rolls": []}})
    return res

# ---------- imagens ----------
def salva(im, caminho, q=85):
    caminho.parent.mkdir(parents=True, exist_ok=True); im.save(caminho, 'WEBP', quality=q, method=6)

def artes_pdf(pag, largura):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdfimages', '-png', '-f', str(pag), '-l', str(pag), PDF, f'{t}/i'], check=True)
        for f in sorted(glob.glob(f'{t}/*.png')):
            im = Image.open(f)
            if im.width == largura and im.height > 500: return im.convert('RGB')
    raise SystemExit(f'arte não encontrada: p. {pag} ({largura})')

def mapa(nome, destino):
    with zipfile.ZipFile(MAPS) as z:
        alvo = next(n for n in z.namelist() if n.endswith(nome))
        im = Image.open(io.BytesIO(z.read(alvo))).convert('RGB')
    a = np.asarray(im).astype(np.int16); g = a.mean(axis=2).astype(np.uint8)
    med = cv2.medianBlur(g, 11).astype(np.int16)
    pontos = ((med - g) > 30) & (med > 140)
    fase = []
    for ax in (0, 1):
        p = (((med - g) > 35) & (med > 200)).sum(axis=ax).astype(float); p -= p.mean(); x = np.arange(len(p))
        passos = np.arange(40, 72, 0.005)
        z_ = [np.sum(p * np.exp(-2j * np.pi * x / s)) for s in passos]; k = int(np.argmax(np.abs(z_)))
        fase.append((passos[k], (-np.angle(z_[k]) / (2 * np.pi) * passos[k]) % passos[k]))
    passo = (fase[0][0] + fase[1][0]) / 2
    # apaga só manchas pequenas (os pontos), sobre piso claro e perto das linhas da grade
    rot, _ = ndimage.label(pontos); area = np.bincount(rot.ravel()); pequeno = (area[rot] < 90) & (rot > 0)
    def perto(n, f): d = (np.arange(n) - f) % passo; return np.minimum(d, passo - d) <= 5
    linhas = perto(g.shape[0], fase[1][1])[:, None] | perto(g.shape[1], fase[0][1])[None, :]
    masc = ndimage.binary_dilation(pequeno & linhas, iterations=2)
    fundo = cv2.medianBlur(a.astype(np.uint8), 13)
    a[masc] = fundo[masc]
    im = Image.fromarray(a.astype(np.uint8))
    esc = 64 / passo
    im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    ox, oy = round(fase[0][1] * esc) % 64, round(fase[1][1] * esc) % 64
    im = im.crop((ox, oy, im.width, im.height))      # grade começa em 0,0: sem deslocamento na cena
    salva(im, destino, 88); print('mapa', nome, 'passo', round(float(passo), 2), im.size)
    return im.size

def token(arte, caixa, destino):
    t = arte.crop(caixa).resize((400, 400), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (1600, 1600), 0); ImageDraw.Draw(m).ellipse((8, 8, 1592, 1592), fill=255)
    t.putalpha(m.resize((400, 400), Image.LANCZOS))
    ImageDraw.Draw(t).ellipse((3, 3, 396, 396), outline=(107, 6, 6, 255), width=8)
    salva(t, destino)

# ---------- documentos ----------
def pasta(tipo, nome, pai, chave, sort=0):
    return {"_id": sid('pasta:' + chave), "name": nome, "type": tipo, "folder": pai, "sorting": "m", "sort": sort,
            "color": "#6b0606", "flags": {}, "_stats": STATS}

def renova(doc, chave):
    doc['_id'] = sid(chave); doc['_stats'] = STATS; doc.pop('_key', None); doc.pop('uuid', None)
    for k, i in enumerate(doc.get('items', [])):
        i['_id'] = sid(f'{chave}:i{k}'); i['_stats'] = STATS; i.pop('_key', None); i['folder'] = None
        for j, e in enumerate(i.get('effects', []) or []):
            e['_id'] = sid(f'{chave}:i{k}:e{j}'); e['_stats'] = STATS; e.pop('_key', None)
    for k, e in enumerate(doc.get('effects', []) or []):
        e['_id'] = sid(f'{chave}:e{k}'); e['_stats'] = STATS; e.pop('_key', None)

TPL = json.load(open(DEV / 'scene-v14-modelo.json', encoding='utf-8'))
out = ROOT / 'packs-src' / 'aventuras'; out.mkdir(parents=True, exist_ok=True)
capa = ROOT / 'assets' / 'capa.webp'
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-png', '-r', '80', '-f', '1', '-l', '1', '-singlefile', PDF, f'{t}/c'], check=True)
    salva(Image.open(f'{t}/c.png').convert('RGB'), capa)

DOC = pymupdf.open(PDF)

def armas_desbravador():
    res = []
    for forma, dano, tipo, extra, m, x in [('Espada Longa', '6d8+32', 'corte', ('2d6', 'fogo'), 19, 2), ('Lança', '6d6+50', 'perfuracao', None, 20, 2),
            ('Machado de Batalha', '6d8+38', 'corte', None, 18, 3), ('Mangual', '6d8+42', 'essencia', None, 20, 2),
            ('Martelo', '6d8+30', 'impacto', ('2d6', 'frio'), 20, 3)]:
        danos = [[dano, tipo, 'weapon'], [extra[0], extra[1], ''] if extra else ['', '', '']]
        res.append({"name": f'Desbravador ({forma})', "type": "arma", "img": "icons/svg/sword.svg", "effects": [], "folder": None,
            "sort": 0, "flags": {}, "ownership": {"default": 0}, "system": {
                "description": {"value": "<p>Forma do Desbravador empunhado pelo avatar (veja a habilidade Desbravador).</p>", "unidentified": ""},
                "criticoM": m, "criticoX": x, "proficiencia": "marcial", "qtd": 1, "espacos": 0, "equipado": 1,
                "rolls": [{"name": "Ataque", "key": "ataque0", "type": "ataque", "parts": [["1d20", "", ""], ["65", "", ""], ["", "", ""]],
                           "adaptavel": "", "versatil": ""},
                          {"name": "Dano", "key": "dano1", "type": "dano", "parts": danos, "versatil": "", "adaptavel": ""}]}})
    return res

def imagens(n):
    """(página, imagem RGB sobre branco) das ilustrações e mapas numerados do desafio."""
    a, b = STARTS[n - 1], (STARTS[n] - 1 if n < 20 else 181)
    vistos = set()
    for p in range(a, b + 1):
        for x, sm, w, h, *_ in DOC[p - 1].get_images(full=True):
            if x in vistos or w < 380 or h < 500 or (w, h) == (796, 1081) or w > 1400 or h in (871, 873): continue
            vistos.add(x)
            pix = pymupdf.Pixmap(DOC, x)
            if pix.colorspace and pix.colorspace.n > 3: pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            if sm: pix = pymupdf.Pixmap(pymupdf.Pixmap(pix, 0) if pix.alpha else pix, pymupdf.Pixmap(DOC, sm))
            im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGBA')
            fundo = Image.new('RGBA', im.size, 'white'); fundo.alpha_composite(im); im = fundo.convert('RGB')
            lo, hi = im.resize((16, 16)).convert('L').getextrema()
            if hi - lo >= 60: yield p, im

SO = [int(x) for x in os.environ.get('SO', '').split(',') if x] or range(1, 21)
for n in SO:
    nome_d = NOMES[n - 1]; titulo_d = f'Desafio de {nome_d}'; NN = f'{n:02d}'
    base = ROOT / 'assets' / f'desafio-{NN}'; url = f'modules/{MOD}/assets/desafio-{NN}'
    destino = base / 'mapas' / 'masmorra.webp'
    w, h = Image.open(destino).size if destino.exists() else mapa(f'Mapa {MAPA.get(nome_d, nome_d)}.png', destino)
    blocos_ = blocos_do(n)

    # handouts: mapas numerados (só mestre) e artes
    mapas_num, artes, por_arte = [], [], {}
    for p, im in imagens(n):
        if im.width in (777, 778) and im.height == 1043: mapas_num.append(im); continue
        if (p, im.width) in IGNORAR_ARTE: continue
        por_arte[(p, im.width)] = im; artes.append(im)
    diarios_img = []
    for k, im in enumerate(mapas_num, 1):
        s_ = f'mapa-numerado-{k}'; salva(im, base / 'handouts' / f'{s_}.webp')
        diarios_img.append((f'Mapa numerado {k} (Mestre)', s_))
    for k, im in enumerate(artes, 1):
        s_ = f'arte-{k}'; salva(im, base / 'handouts' / f'{s_}.webp'); diarios_img.append((f'Arte {k} - {nome_d}', s_))

    # tokens
    tokens = {}
    for pag, larg, criatura, caixa in TOKENS.get(n, []):
        token(por_arte[(pag, larg)] if (pag, larg) in por_arte else artes_pdf(pag, larg), caixa, base / 'tokens' / f'{slug(criatura)}.webp')
        tokens[criatura] = slug(criatura)
    for chave, lst in CABECAS.items():
        if chave not in por_arte: continue
        im = por_arte[chave]
        for criatura, cx, cy, lado in lst:
            r = lado * im.width / 2; x, y = cx * im.width, cy * im.height
            caixa = (int(max(0, x - r)), int(max(0, y - r)), int(max(0, x - r) + 2 * r), int(max(0, y - r) + 2 * r))
            token(im, caixa, base / 'tokens' / f'{slug(criatura)}.webp'); tokens[criatura] = slug(criatura)

    folders, fid = [], {}
    for tipo in ('Actor', 'Scene', 'JournalEntry'):
        r = pasta(tipo, TITLE, None, 'raiz:' + tipo)
        k = pasta(tipo, f'{NN} - {titulo_d}', r['_id'], f'{tipo}:{n}', n * 100000)
        folders += [r, k]; fid[tipo] = k['_id']

    atores = fichas(n, blocos_)
    for a, bl in zip(atores, blocos_):
        nome = bl['name']; a['name'] = nome; a['prototypeToken']['name'] = nome
        img = f'{url}/tokens/{tokens[nome]}.webp' if nome in tokens else 'icons/svg/mystery-man.svg'
        a['img'] = img; a['prototypeToken']['texture']['src'] = img
        a['items'] = [i for i in a['items'] if i['type'] != 'poder'] + habilidades(bl['ficha'], nome)
        if nome == 'Avatar de Valkaria':
            a['items'] = [i for i in a['items'] if i['type'] != 'tesouro'] + armas_desbravador()
        if bl['S']:
            at = a['system'].get('attributes', {})
            if 'nd' in at: at['nd'] = 'S'
            if 'nd' in a['system'].get('detalhes', {}): a['system']['detalhes']['nd'] = 'S'
    texto = ' '.join(DOC[p - 1].get_text() for p in range(STARTS[n - 1], (STARTS[n] if n < 20 else 182)))
    texto = re.sub(r'\s+', ' ', texto.replace('-\n', ''))
    proprios = {a['name'].lower() for a in atores}
    for chave, mon in AMEACAS.items():
        if chave not in proprios and re.search(rf'\b{re.escape(mon["name"])}s?\b[^.()]{{0,20}}\((?:veja )?(?:Tormenta20|T20|p\.)', texto, re.I) and chave not in ('bandido', 'dragão adulto', 'hidra', 'lagash'):
            atores.append(copy.deepcopy(mon))
    for a in atores: ajustes.ajusta_ator(a)
    for k, a in enumerate(atores):
        renova(a, f'ator:{n}:{a["name"]}'); a['folder'] = fid['Actor']; a['sort'] = (k + 1) * 100000

    cena = copy.deepcopy(TPL)
    cena.update({'_id': sid(f'cena:{n}'), 'name': f'Masmorra - {titulo_d}', 'folder': fid['Scene'], 'width': w, 'height': h,
                 'padding': 0, 'shiftX': 0, 'shiftY': 0, 'flags': {}, '_stats': STATS})
    cena['grid'].update({'size': 64, 'alpha': 0.2, 'distance': 1.5, 'units': 'm'})
    cena['levels'][0].update({'name': cena['name'], '_stats': STATS})
    cena['levels'][0]['background']['src'] = f'{url}/mapas/masmorra.webp'

    diarios = []
    for k, (nome, s_) in enumerate(diarios_img):
        diarios.append({"_id": sid(f'diario:{n}:{s_}'), "name": nome, "folder": fid['JournalEntry'], "sort": (k + 1) * 100000,
            "ownership": {"default": 0}, "flags": {}, "_stats": STATS, "pages": [{"_id": sid(f'pagina:{n}:{s_}'), "name": nome,
            "type": "image", "title": {"show": True, "level": 1}, "image": {"caption": ""}, "text": {"format": 1},
            "video": {"controls": True, "volume": 0.5}, "src": f'{url}/handouts/{s_}.webp', "system": {}, "sort": 0,
            "ownership": {"default": -1}, "flags": {}, "_stats": STATS}]})

    aid = sid(f'aventura:{n}')
    doc = {"_id": aid, "_key": f"!adventures!{aid}", "name": f"{NN} - {titulo_d}", "img": f'modules/{MOD}/assets/capa.webp',
           "caption": f"{TITLE} - {titulo_d}", "description": f"<p>{titulo_d}.</p>",
           "folder": None, "sort": n * 100000, "actors": atores, "scenes": [cena], "journal": diarios, "items": [],
           "tables": [], "macros": [], "cards": [], "playlists": [], "combats": [], "folders": folders,
           "flags": {}, "_stats": STATS}
    (out / f'{NN}_{aid}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    print(titulo_d, '| atores', len(atores), '| tokens', len(tokens), '| diários', len(diarios), flush=True)
    for a in atores[:len(blocos_)]:
        t = [i['type'] for i in a['items']]; A = a['system']['attributes']
        bul = sum(l.startswith('•') for l in next(b for b in blocos_ if b['name'] == a['name'])['ficha']['linhas'])
        print(f"   {a['name'][:30]:30} pv {A['pv'].get('max')} def {A['defesa'].get('base')} armas {t.count('arma')} hab {t.count('poder')} "
              f"magias {t.count('magia')}/{bul} efeitos {sum(len(i.get('effects', [])) for i in a['items'])}", flush=True)
