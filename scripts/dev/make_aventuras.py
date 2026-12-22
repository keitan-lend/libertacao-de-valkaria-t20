#!/usr/bin/env python3
"""Gera packs-src/aventuras e assets/ dos desafios. Rodar da raiz do módulo:
python scripts/dev/make_aventuras.py <livro.pdf> <mapas.zip> <pasta-do-sistema>
Requer pdfplumber, pillow, numpy, scipy, opencv, poppler e Node."""
import sys, os, re, io, json, copy, glob, hashlib, subprocess, tempfile, zipfile
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy import ndimage

PDF, MAPS, SYS = map(os.path.abspath, sys.argv[1:4])
DEV = Path(__file__).resolve().parent; ROOT = DEV.parent.parent; sys.path.insert(0, str(DEV))
import blocos, statblocks as S
Image.MAX_IMAGE_PIXELS = None
MOD = 'libertacao-de-valkaria-t20'; TITLE = 'A Libertação de Valkaria'

DESAFIOS = [
 {'n': 1, 'titulo': 'Desafio de Allihanna', 'pags': (57, 61), 'mapa': 'Mapa Alihanna.png',
  'blocos': [('Fallandi', 'fallandi'), ('Urso Protetor', 'urso-protetor'), ('Serval', 'serval')],
  'extras': ['Lobo', 'Centauro Combatente'], 'numerado': (59, 778),
  'artes': [(61, 631, 'Fallandi e seus companheiros', 'fallandi-e-companheiros')],
  'tokens': {'urso-protetor': (0, (60, 10, 240, 190)), 'fallandi': (0, (215, 110, 385, 280)), 'serval': (0, (385, 350, 565, 530))}},
 {'n': 2, 'titulo': 'Desafio de Ragnar', 'pags': (62, 68), 'mapa': 'Mapa Ragnar.png',
  'blocos': [('Bandido Goblin', None), ('Chiisaku, o Ogro Mago', None), ('Graordek, o Fanático de Ragnar', None),
             ('Hobgoblin Patife', None), ('Ogro Carrasco', None), ('Orc Ladino', None),
             ('Rornagar, o Conquistador Esquecido', 'rornagar')],
  'extras': ['Goblin Salteador'], 'numerado': (64, 778),
  'artes': [(66, 765, 'Rornagar', 'rornagar')],
  'tokens': {'rornagar': (0, (125, 60, 305, 240))}},
 {'n': 3, 'titulo': 'Desafio de Glórienn', 'pags': (69, 74), 'mapa': 'Mapa Glórienn.png',
  'blocos': [('Arqueiro de Glórienn', None), ('Caçador de Glórienn', None), ('Menestrel Elfo', None),
             ('Sharin, Guardiã de Glórienn', 'sharin')],
  'extras': [], 'numerado': (70, 778),
  'artes': [(72, 400, 'Elfa da masmorra', 'elfa'), (74, 482, 'Sharin, a guardiã', 'sharin')],
  'tokens': {'sharin': (1, (175, 110, 320, 255))}},
]

def sid(s):
    a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    n = int(hashlib.sha256(('libvalk:av:' + s).encode()).hexdigest(), 16); out = ''
    for _ in range(16):
        n, r = divmod(n, 62); out += a[r]
    return out

STATS = {"coreVersion": "14.369", "systemId": "tormenta20", "systemVersion": "1.6.7"}

# ---------- blocos ----------
def blocos_do(d):
    brutos = [L for _, _, _, L in S.blocks(PDF, *d['pags'])]
    nds = [(nd) for _, _, nd, _ in S.blocks(PDF, *d['pags'])]
    out = [['\n'.join(L), nd] for L, nd in zip(brutos, nds)]
    if d['n'] == 2:   # Rornagar: título em duas linhas, o extrator não reconhece
        col = blocos.columns(PDF, 68)[1]
        i = next(k for k, l in enumerate(col) if l.strip().startswith('Rornagar, O'))
        out.append(['\n'.join(['Rornagar ND 2'] + col[i + 2:]).replace('Perícias.', 'Perícias'), '2'])
    assert len(out) == len(d['blocos']), (d['titulo'], len(out))
    res = []
    for (txt, nd), (nome, tok) in zip(out, d['blocos']):
        # remove o quadro lateral que cai no meio da ficha do Graordek
        txt = re.sub(r'\n\s*Helendira e os Prisioneiros.*?(?=\n\s*Destruidor de Infiéis)', '', txt, flags=re.S)
        txt = re.sub(r'(?m) e\s*$(?<=\. e)', '', txt)
        txt = re.sub(r'(?<=[a-zà-ú])-\n\s*(?=[a-zà-ú])', '', txt)
        linhas = txt.split('\n'); linhas[0] = f'{nome}    ND {nd}'
        res.append({'name': nome, 'nd': nd, 'text': '\n'.join(linhas), 'token': tok})
    return res

def fichas(d):
    with tempfile.TemporaryDirectory() as t:
        b, a = f'{t}/b.json', f'{t}/a.json'
        json.dump(blocos_do(d), open(b, 'w'), ensure_ascii=False)
        r = subprocess.run(['node', 'build.mjs', b, a, str(d['n'])], cwd=DEV / 'statblock-harness',
                           env={**os.environ, 'T20_SYS': SYS}, capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stderr[-3000:])
        print(r.stdout)
        return json.load(open(a))

AMEACAS = {}
for f in glob.glob(f'{SYS}/src/packs/ameacas/**/*.json', recursive=True):
    j = json.load(open(f, encoding='utf-8'))
    if j.get('type') == 'npc': AMEACAS.setdefault(j['name'].lower(), j)

# ---------- habilidades (nomes declarados: o livro usa Title Case e o parser perde várias) ----------
HABILIDADES = {
 'Fallandi': ['Armadura de Allihanna', 'Companheiros Animais'], 'Urso Protetor': ['Agarrar Aprimorado'],
 'Serval': ['Bote Felino'], 'Chiisaku, o Ogro Mago': ['Covarde Demais…', '…Para Dar a Cara!'],
 'Graordek, o Fanático de Ragnar': ['Destruidor de Infiéis', 'Saborear o Medo', 'Toque de Ruína'],
 'Hobgoblin Patife': ['Disparo Canalha', 'Saque Rápido'], 'Ogro Carrasco': ['Silencioso Demais…', '…e Bastante Mortal'],
 'Orc Ladino': ['Ataque Furtivo', 'Feroz', 'Fúria'],
 'Rornagar, o Conquistador Esquecido': ['Conspurcar', 'Expurgo dos Elfos', 'Fúria Divina', 'Saborear o Medo'],
 'Arqueiro de Glórienn': ['Arco Arcano'], 'Caçador de Glórienn': ['Marcar Inimigo', 'Saque Rápido'],
 'Menestrel Elfo': ['Distrair', 'Estilo de Arremesso'],
 'Sharin, Guardiã de Glórienn': ['Arcano de Batalha', 'Magia Acelerada', 'Memórias da Queda']}
EXEC = {'padrão': 'standard', 'movimento': 'move', 'completa': 'full', 'livre': 'free', 'reação': 'reaction'}

def junta(linhas):
    s = ''
    for l in (x.strip() for x in linhas):
        if s.endswith('-') and l[:1].islower(): s = s[:-1] + l
        else: s = (s + ' ' + l).strip()
    return s

def habilidades(nome, texto):
    linhas = texto.split('\n'); nomes = HABILIDADES.get(nome, [])
    ini = []
    for h in nomes:
        i = next((k for k, l in enumerate(linhas) if l.strip().startswith(h)), None)
        if i is None: raise SystemExit(f'habilidade não encontrada: {nome}: {h}')
        ini.append(i)
    res = []
    for h, i in zip(nomes, ini):
        fim = i + 1
        while fim < len(linhas) and fim not in ini and not re.match(r'\s*(Magias |For [-–\d]|Perícias|Equipamento|Tesouro)', linhas[fim]):
            fim += 1
        corpo = junta(linhas[i:fim])[len(h):].strip()
        ex, pm = '', 0
        m = re.match(r'\(([^)]*)\)\s*', corpo)
        if m:
            partes = m.group(1).split(','); ex = EXEC.get(partes[0].strip().lower(), '')
            custo = re.search(r'(\d+) PM', m.group(1)); pm = int(custo.group(1)) if custo else 0
            corpo = corpo[m.end():]
        res.append({"name": h, "type": "poder", "img": "systems/tormenta20/icons/poderes/combate.webp", "effects": [],
                    "folder": None, "sort": 0, "flags": {}, "ownership": {"default": 0},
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
        passos = np.arange(63.2, 63.9, 0.005)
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
for f in out.glob('*.json'): f.unlink()
capa = ROOT / 'assets' / 'capa.webp'
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-png', '-r', '80', '-f', '1', '-l', '1', '-singlefile', PDF, f'{t}/c'], check=True)
    salva(Image.open(f'{t}/c.png').convert('RGB'), capa)

for d in DESAFIOS:
    n, NN = d['n'], f"{d['n']:02d}"; base = ROOT / 'assets' / f'desafio-{NN}'; url = f'modules/{MOD}/assets/desafio-{NN}'
    destino = base / 'mapas' / 'masmorra.webp'
    w, h = Image.open(destino).size if destino.exists() else mapa(d['mapa'], destino)
    artes = []
    for pag, larg, nome, slug in d['artes']:
        im = artes_pdf(pag, larg); salva(im, base / 'handouts' / f'{slug}.webp'); artes.append((nome, slug, im))
    for slug, (i, caixa) in d['tokens'].items():
        token(artes[i][2], caixa, base / 'tokens' / f'{slug}.webp')
    salva(artes_pdf(d['numerado'][0], d['numerado'][1]), base / 'handouts' / 'mapa-numerado.webp')

    folders, fid = [], {}
    for tipo in ('Actor', 'Scene', 'JournalEntry'):
        r = pasta(tipo, TITLE, None, 'raiz:' + tipo)
        k = pasta(tipo, f"{NN} - {d['titulo']}", r['_id'], f'{tipo}:{n}', n * 100000)
        folders += [r, k]; fid[tipo] = k['_id']

    atores = fichas(d)
    for a, bloco, (nome, tok) in zip(atores, blocos_do(d), d['blocos']):
        a['items'] = [i for i in a['items'] if i['type'] != 'poder'] + habilidades(nome, bloco['text'])
        img = f'{url}/tokens/{tok}.webp' if tok in d['tokens'] else 'icons/svg/mystery-man.svg'
        a['img'] = img; a['prototypeToken']['texture']['src'] = img
    for nome in d['extras']:
        if nome.lower() not in AMEACAS: print('AVISO: fora do compêndio de ameaças:', nome); continue
        atores.append(copy.deepcopy(AMEACAS[nome.lower()]))
    for k, a in enumerate(atores):
        renova(a, f'ator:{n}:{a["name"]}'); a['folder'] = fid['Actor']; a['sort'] = (k + 1) * 100000

    cena = copy.deepcopy(TPL)
    cena.update({'_id': sid(f'cena:{n}'), 'name': f"Masmorra - {d['titulo']}", 'folder': fid['Scene'], 'width': w, 'height': h,
                 'padding': 0, 'shiftX': 0, 'shiftY': 0, 'flags': {}, '_stats': STATS})
    cena['grid'].update({'size': 64, 'alpha': 0.2, 'distance': 1.5, 'units': 'm'})
    cena['levels'][0].update({'name': cena['name'], '_stats': STATS})
    cena['levels'][0]['background']['src'] = f'{url}/mapas/masmorra.webp'

    diarios = []
    for k, (nome, slug) in enumerate([('Mapa numerado (Mestre)', 'mapa-numerado')] + [(a, b) for a, b, _ in artes]):
        diarios.append({"_id": sid(f'diario:{n}:{slug}'), "name": nome, "folder": fid['JournalEntry'], "sort": (k + 1) * 100000,
            "ownership": {"default": 0}, "flags": {}, "_stats": STATS, "pages": [{"_id": sid(f'pagina:{n}:{slug}'), "name": nome,
            "type": "image", "title": {"show": True, "level": 1}, "image": {"caption": ""}, "text": {"format": 1},
            "video": {"controls": True, "volume": 0.5}, "src": f'{url}/handouts/{slug}.webp', "system": {}, "sort": 0,
            "ownership": {"default": -1}, "flags": {}, "_stats": STATS}]})

    aid = sid(f'aventura:{n}')
    doc = {"_id": aid, "_key": f"!adventures!{aid}", "name": f"{NN} - {d['titulo']}", "img": f'modules/{MOD}/assets/capa.webp',
           "caption": f"{TITLE} - {d['titulo']}", "description": "<p>Desafio para personagens de 1º nível.</p>",
           "folder": None, "sort": n * 100000, "actors": atores, "scenes": [cena], "journal": diarios, "items": [],
           "tables": [], "macros": [], "cards": [], "playlists": [], "combats": [], "folders": folders,
           "flags": {}, "_stats": STATS}
    (out / f'{NN}_{aid}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    print(d['titulo'], 'atores', len(atores), 'diários', len(diarios))
