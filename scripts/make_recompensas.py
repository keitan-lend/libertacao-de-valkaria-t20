#!/usr/bin/env python3
"""Gera packs-src/recompensas a partir do PDF do livro e dos compêndios do sistema.
Uso: python make_recompensas.py <livro.pdf> <pasta-do-sistema-Tormenta20>"""
import sys, re, json, copy, hashlib, glob, html
from pathlib import Path
import pdfplumber

PDF, SYS = sys.argv[1], Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / 'packs-src' / 'recompensas'
OUT.mkdir(parents=True, exist_ok=True)
ICON = 'systems/tormenta20/icons/poderes/origem.webp'

def sid(s):
    a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    n = int(hashlib.sha256(('libvalk:' + s).encode()).hexdigest(), 16); out = ''
    for _ in range(16):
        n, r = divmod(n, 62); out += a[r]
    return out

# ---------- leitura das colunas ----------
def split(words):
    """Posição da calha entre as colunas (varia entre páginas pares e ímpares)."""
    hits = {x: sum(w['x0'] < x < w['x1'] for w in words) for x in range(270, 321)}
    low = min(hits.values()); free = [x for x, n in hits.items() if n == low]
    runs = [[free[0]]]
    for x in free[1:]:
        if x == runs[-1][-1] + 1: runs[-1].append(x)
        else: runs.append([x])
    best = max(runs, key=len)
    return best[len(best) // 2]
def lines(pages):
    with pdfplumber.open(PDF) as pdf:
        for n in pages:
            pg = pdf.pages[n - 1]
            words = pg.extract_words(extra_attrs=['fontname', 'size', 'non_stroking_color'], x_tolerance=1.5)
            mid = split([w for w in words if 'Iowan' in w['fontname'] and w['size'] > 9])
            for col in (0, 1):
                ws = [w for w in words if (w['x0'] >= mid) == bool(col) and w['top'] < pg.height - 40
                      and re.search('Iowan|Tormenta20-Regular', w['fontname']) and w['size'] > 9
                      and tuple(w['non_stroking_color'] or ()) != (1.0, 1.0, 1.0)]
                rows = []
                for w in sorted(ws, key=lambda w: (w['top'], w['x0'])):
                    if rows and abs(w['top'] - rows[-1][0]['top']) < 3: rows[-1].append(w)
                    else: rows.append([w])
                for r in rows:
                    r.sort(key=lambda w: w['x0'])
                    head = 'Tormenta20' in r[0]['fontname']
                    if head and r[0]['size'] < 12: continue
                    yield (head, r[0]['x0'], ' '.join(w['text'] for w in r))

def sections(pages):
    out, title, body = [], None, []
    for head, x, t in lines(pages):
        if head:
            if title is not None and not body: title += ' ' + t; continue
            if title is not None: out.append((title, body))
            title, body = t, []
        elif title is not None:
            body.append((x, t))
    out.append((title, body))
    return out

def paragraphs(body):
    pars, prevx = [], None
    for x, t in body:
        new = not pars or t.startswith('•') or (pars[-1].endswith(('.', ':')) and x > prevx + 6) \
              or t.startswith(('Itens.', 'Benefício.'))
        if new: pars.append(t)
        elif pars[-1].endswith('-'):
            pars[-1] = (pars[-1] if t[0].isupper() else pars[-1][:-1]) + t
        else: pars[-1] += ' ' + t
        prevx = x
    return pars

def to_html(pars):
    return ''.join(f'<p>{html.escape(p, quote=False)}</p>' for p in pars)

def find(secs, name):
    key = re.sub(r'\W', '', name).lower()
    for t, b in secs:
        if re.sub(r'\W', '', t).lower().endswith(key): return paragraphs(b)
    raise SystemExit('secao nao encontrada: ' + name + ' em ' + str([t for t, _ in secs]))

# ---------- documentos ----------
docs = []
def stats():
    return {"coreVersion": "14.369", "systemId": "tormenta20", "systemVersion": "1.6.7"}

def folder(name, parent=None, sort=0):
    fid = sid('folder:' + name + (parent or ''))
    docs.append({"_id": fid, "name": name, "type": "Item", "folder": parent, "sorting": "m", "sort": sort,
                 "color": "#6b0606", "flags": {}, "_stats": stats(), "_key": f"!folders!{fid}"})
    return fid

def change(k, v, t='add'):
    return {"key": k, "value": v, "type": t, "priority": None, "phase": "initial"}

def effect(item, name, changes, disabled=False, onuse=False, custo=None, transfer=True):
    eid = sid(item['_id'] + name)
    item['effects'].append({
        "_id": eid, "name": name, "img": item['img'], "type": "base", "transfer": transfer and not onuse,
        "disabled": disabled or onuse, "origin": None, "tint": "#ffffff", "statuses": [], "sort": 0, "flags": {},
        "description": "", "duration": {"value": None, "units": "seconds", "expiry": None, "expired": False},
        "system": {"changes": changes, "targets": [], "status": None, "onuse": onuse,
                   "abilityUse": {"description": "", "automatic": False, "aumenta": False, "custo": custo, "names": [], "types": []},
                   "aura": {"isAura": False, "range": 0}, "identifier": "", "upgrade": {"type": None, "itemType": []}},
        "_stats": stats(), "_key": f"!items.effects!{item['_id']}.{eid}"})

def item(name, typ, fol, system, img, key=None):
    iid = sid('item:' + (key or name))
    d = {"_id": iid, "name": name, "type": typ, "img": img, "folder": fol, "effects": [], "system": system,
         "sort": 0, "flags": {}, "ownership": {"default": 0}, "_stats": stats(), "_key": f"!items!{iid}"}
    docs.append(d); return d

def poder(name, fol, tipo, sub, pars, page, custo=0, exe='passive', img=ICON):
    return item(name, 'poder', fol, {
        "description": {"value": to_html(pars), "unidentified": ""},
        "source": f"A Libertação de Valkaria, p. {page}", "tipo": tipo, "subtipo": sub,
        "ativacao": {"custo": custo, "condicao": "", "execucao": exe, "qtd": "", "special": ""},
        "rolls": []}, img)

# ---------- modelos do sistema ----------
def system_docs(pattern):
    for f in glob.glob(str(SYS / 'src/packs' / pattern), recursive=True):
        yield json.load(open(f, encoding='utf-8'))

ITEMS = {}
for d in system_docs('equipamentos/**/*.json'):
    if d.get('type') == 'arma': ITEMS.setdefault(d['name'], d)
ENCH = {}
for d in system_docs('efeitos/**/Armas_*/base_*.json'):
    ENCH.setdefault(d['name'], d)

def arma(name, base, fol, pars, page, enchants, key=None):
    if base not in ITEMS: raise SystemExit('arma base ausente: ' + base + ' ' + str(sorted(ITEMS)))
    sysd = copy.deepcopy(ITEMS[base]['system'])
    sysd['description'] = {"value": to_html(pars), "unidentified": ""}
    sysd['source'] = f"A Libertação de Valkaria, p. {page}"
    sysd['preco'] = 0
    d = item(name, 'arma', fol, sysd, ITEMS[base]['img'], key)
    for en in enchants:
        e = copy.deepcopy(ENCH[en]); eid = sid(d['_id'] + en)
        e.update({"_id": eid, "_stats": stats(), "folder": None, "_key": f"!items.effects!{d['_id']}.{eid}"})
        d['effects'].append(e)
    return d

def equipamento(name, fol, pars, page, img):
    return item(name, 'equipamento', fol, {
        "description": {"value": to_html(pars), "unidentified": ""},
        "source": f"A Libertação de Valkaria, p. {page}", "tipo": "acessorio",
        "qtd": 1, "espacos": 0, "preco": 0}, img)

# ---------- distinções ----------
secs = sections([188, 189, 190, 191])
dist = folder('Distinções', sort=100)
and_f = folder('Andarilho do Horizonte', dist)
AND = 'Andarilho do Horizonte'

tril = find(secs, 'trilheiro')
poder('Trilheiro (Marca)', and_f, 'distincao', AND, tril, 184, img='icons/svg/wingfoot.svg')

dom = find(secs, 'domínio de terreno')
dom = dom[:next((i for i, p in enumerate(dom) if p.startswith('Pré-requisitos: treinado')), len(dom) - 1) + 1]
d = poder('Domínio de Terreno', and_f, 'distincao', AND, dom, '184–185')
MV = 'system.attributes.movement.'
RD = 'system.tracos.resistencias.{}.bonus'
terrenos = {
    'Aquático': [change(MV + 'swim.base', 9)], 'Ártico': [change(RD.format('frio'), 5)],
    'Colina': [change('system.modificadores.ataque.geral', 2)],
    'Deserto': [change(RD.format('fogo'), 5), change('system.tracos.ic.value', 'cansaco')],
    'Floresta': [change('system.pericias.furt.bonus', 2)],
    'Montanha': [change(RD.format('eletricidade'), 5), change(MV + 'climb.base', 9)],
    'Pântano': [change(RD.format('acido'), 5)],
    'Planície': [change('system.pericias.atle.bonus', 2), change(MV + 'walk.base', 3)],
    'Subterrâneo': [change('system.attributes.sentidos.value', 'escuro')],
    'Urbano': [change(RD.format('psiquico'), 5)]}
for t, ch in terrenos.items():
    effect(d, f'Domínio de Terreno: {t}', ch, disabled=True)
effect(d, 'Arma gélida (Ártico)', [change('dano', '1d6[frio]')], onuse=True, custo=1)

for nome, pg in [('Domínio Planar', 185), ('Explorador do Horizonte', 185), ('Já Vi de Tudo', 185),
                 ('Lá Onde Não Há Horizonte', 185)]:
    poder(nome, and_f, 'distincao', AND, find(secs, nome), pg)

cav_f = folder('Cavaleiro Libertador', dist)
CAV = 'Cavaleiro Libertador'
fl = find(secs, 'flâmula do libertador')
poder('Flâmula do Libertador (Marca)', cav_f, 'distincao', CAV, fl, 186, img='icons/svg/tower-flag.svg')
equipamento('Tabardo do Cavaleiro Libertador', cav_f, fl[1:] or fl, 186, 'icons/svg/shield.svg')

p = poder('Inspirar Bravura', cav_f, 'distincao', CAV, find(secs, 'inspirar bravura'), 186, custo=2, exe='')
effect(p, 'Inspirar Bravura (aura ativa: dano)', [change('system.modificadores.dano.geral', 2)], disabled=True)
poder('Campeão da Deusa', cav_f, 'distincao', CAV, find(secs, 'campeão da deusa'), 186, custo=2, exe='move')
p = poder('Desafiar o Perigo', cav_f, 'distincao', CAV, find(secs, 'desafiar o perigo'), '186–187')
effect(p, 'Desafiar o Perigo (em desvantagem)', [change('system.modificadores.pericias.geral', 1),
       change('system.attributes.defesa.bonus', 1)], disabled=True)
p = poder('Habilidade de Herói', cav_f, 'distincao', CAV, find(secs, 'habilidade de herói'), 187)
for k, n in [('for', 'Força'), ('des', 'Destreza'), ('con', 'Constituição'), ('int', 'Inteligência'),
             ('sab', 'Sabedoria'), ('car', 'Carisma')]:
    effect(p, f'Habilidade de Herói: +1 {n}', [change(f'system.atributos.{k}.bonus', 1)], disabled=True)
poder('Por Valkaria!', cav_f, 'distincao', CAV, find(secs, 'por valkaria!'), 187, custo=2, exe='standard')

# ---------- origem e Escolhidos dos Deuses ----------
secs = sections([192, 193, 194, 195])
orig = folder('Origem: Criação dos Deuses', sort=200)
pars = find(secs, 'criação dos deuses')
o = poder('Criação dos Deuses', orig, 'origem', 'Criação dos Deuses', pars, 189)
for k in ('luz', 'trevas'):
    effect(o, f'Redução de dano 5 ({k})', [change(RD.format(k), 5)], disabled=True)
effect(o, '+1 PM (divindade sorteada)', [change('system.attributes.pm.bonus.total', 1)], disabled=True)
equipamento('Lembrança do Plano Natal', orig, [p for p in pars if p.startswith('Itens.')] or pars, 189,
            'icons/svg/sun.svg')

esc = folder('Escolhido dos Deuses', sort=300)
base = find(secs, 'novo poder geral: escolhido dos deuses')
poder('Escolhido dos Deuses', esc, 'geral', '', base, 189)

deuses = ['Aharadak', 'Allihanna', 'Arsenal/Keen', 'Azgher', 'Glórienn', 'Hyninn', 'Kallyadranoch', 'Khalmyr',
          'Lena', 'Lin-Wu', 'Marah', 'Megalokk', 'Nimb', 'Oceano', 'Ragnar', 'Sszzaas', 'Tanna-Toh', 'Tauron',
          'Tenebra', 'Thwor', 'Thyatis', 'Valkaria', 'Wynna']
P = lambda k, v: change(f'system.pericias.{k}.bonus', v)
E = {}
for i, g in enumerate(deuses):
    nome = g.replace('/Keen', '/Keenn')
    E[g] = poder(f'Escolhido dos Deuses ({nome})', esc, 'geral', '', find(secs, 'escolhido de ' + g),
                 189 if i <= 8 else 190 if i <= 15 else 191)

ic = lambda v: change('system.tracos.ic.value', v)
effect(E['Arsenal/Keen'], 'Aura de austeridade', [P('dipl', -2), change('system.modificadores.ataque.geral', 1)])
effect(E['Arsenal/Keen'], 'Margem de ameaça +1', [change('criticoM', -1)], onuse=True)
effect(E['Arsenal/Keen'], 'Menos da metade dos PV (ataque +1 extra)',
       [change('system.modificadores.ataque.geral', 1)], disabled=True)
effect(E['Hyninn'], 'Raposa (Furtividade)', [P('furt', 2)])
effect(E['Lin-Wu'], 'Aura de honradez', [P('vont', 2)])
effect(E['Marah'], 'Graça celestial', [P('ades', 2), P('atua', 2), P('dipl', 2)])
effect(E['Ragnar'], 'Sangue goblinoide', [change('system.modificadores.dano.geral', 1)])
effect(E['Sszzaas'], 'Discrição', [P('furt', 2)])
effect(E['Khalmyr'], 'Imunidade a encantamento e confusão', [ic('encantamento'), ic('confuso')])
effect(E['Aharadak'], 'Imunidade a metamorfose', [ic('metamorfose')])
effect(E['Tenebra'], 'Aura de sombras', [P('furt', 5), change(RD.format('luz'), 5)], disabled=True)
effect(E['Oceano'], 'Natação (ajuste ao seu deslocamento)', [change(MV + 'swim.base', 9)])
for k, n in [('int', 'Inteligência'), ('sab', 'Sabedoria'), ('car', 'Carisma')]:
    effect(E['Wynna'], f'PM + {n}', [change(f'system.attributes.pm.atributos.{k}', True)], disabled=True)
for k, n in [('for', 'Força'), ('des', 'Destreza'), ('con', 'Constituição'), ('int', 'Inteligência'),
             ('sab', 'Sabedoria'), ('car', 'Carisma')]:
    effect(E['Nimb'], f'Caos: +2 {n} (1 PM)', [change(f'system.atributos.{k}.bonus', 2)], disabled=True)

effect(E['Tauron'], 'Força do touro +4 (ataque)', [change('ataque', 4)], onuse=True, custo=2)
effect(E['Tauron'], 'Força do touro: Atletismo +4', [P('atle', 4)], disabled=True)
effect(E['Thwor'], 'Roda do Akzath: perícia +2', [change('system.modificadores.pericias.geral', 2)], disabled=True)
effect(E['Glórienn'], 'Contra não elfos: perícias de Carisma +2',
       [P(k, 2) for k in ('ades', 'atua', 'dipl', 'enga', 'inti', 'joga')], disabled=True)

# armas naturais do Escolhido de Megalokk
for nome_, dano in [('Cauda', 'impacto'), ('Chifres', 'perfuracao'), ('Mordida', 'perfuracao')]:
    a = arma(f'{nome_} (Escolhido de Megalokk)', 'Maça', esc,
             find(sections([192, 193, 194, 195]), 'escolhido de Megalokk'), 190, [])
    s_ = a['system']; s_['espacos'] = 0; s_['peso'] = 0; s_['criticoM'] = 20; s_['criticoX'] = 2
    s_['proficiencia'] = 'natural'; s_['empunhadura'] = 'uma'
    for r in s_['rolls']:
        if r['type'] == 'dano': r['parts'][0][0:2] = ['1d6', dano]

# ---------- prêmios dos Libertadores ----------
prem = folder('Prêmios dos Libertadores', sort=400)

def plain(page, cols=(0, 1)):
    ls = []
    with pdfplumber.open(PDF) as pdf:
        pg = pdf.pages[page - 1]
        words = [w for w in pg.extract_words(extra_attrs=['fontname', 'size'], x_tolerance=1.5)
                 if 'Iowan' in w['fontname'] and 9 < w['size'] < 9.8 and w['top'] < pg.height - 40]
        mid = split(words)
        for col in cols:
            rows = []
            for w in sorted((w for w in words if (w['x0'] >= mid) == bool(col)), key=lambda w: (w['top'], w['x0'])):
                if rows and abs(w['top'] - rows[-1][0]['top']) < 3: rows[-1].append(w)
                else: rows.append([w])
            ls += [' '.join(w['text'] for w in sorted(r, key=lambda w: w['x0'])) for r in rows]
    return ls

def join(ls):
    s = ''
    for l in ls:
        if s.endswith('-') and l[:1].islower(): s = s[:-1] + l
        else: s = (s + ' ' + l).strip()
    return s

t = join(plain(185))
imo = t[t.index('Imortalidade.'):t.index('Companhia da Deusa.')].strip()
p = poder('Imortalidade (Prêmio dos Libertadores)', prem, 'geral', '', [imo], 181)
effect(p, 'Imortalidade', [ic('cansaco'), ic('fatigado'), ic('exausto'), ic('metabolismo'), ic('envenenado')])

t = join(plain(186))
a, b = t.index('Durante suas andanças'), t.index('o encanto indicado.') + len('o encanto indicado.')
desb = t[a:b]
cut = [desb.index('O Desbravador é um mangual'), desb.index('Por fim, refletindo')]
desc = [desb[:cut[0]].strip(), desb[cut[0]:cut[1]].strip(), desb[cut[1]:].strip()]
BASE = ['Precisa', 'Energética', 'Anticriatura']
arm = folder('O Desbravador', prem)
arma('Desbravador', 'Mangual', arm, desc, 182, BASE)
for rot, base_, extra in [('Espada Longa Flamejante', 'Espada longa', 'Flamejante'),
                          ('Lança Congelante', 'Lança', 'Congelante'), ('Maça Elétrica', 'Maça', 'Elétrica'),
                          ('Machado de Guerra Ameaçador', 'Machado de guerra', 'Ameaçadora'),
                          ('Pique Defensor', 'Pique', 'Defensora')]:
    if base_ not in ITEMS:
        base_ = next(k for k in ITEMS if k.lower() == base_.lower())
    arma(f'Desbravador ({rot})', base_, arm, desc, 182, BASE + [extra])

sys.path.insert(0, str(Path(__file__).resolve().parent / 'dev'))
import ajustes
for doc in docs: ajustes.ajusta_item(doc)

for f in OUT.glob('*.json'): f.unlink()
for doc in docs:
    slug = re.sub(r'[^a-z0-9]+', '-', doc['name'].lower()).strip('-')
    (OUT / f"{slug}_{doc['_id']}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
assert len({d['_id'] for d in docs}) == len(docs)
for d in docs:
    if 'system' in d:
        txt = re.sub('<[^>]+>', ' ', d['system']['description']['value'])
        print(f"{d['type'][:5]:5} {d['name'][:45]:45} {len(txt):5} {len(d['effects']):2} | {txt[:50].strip()} … {txt[-45:].strip()}")
