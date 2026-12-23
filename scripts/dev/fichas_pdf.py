"""Lê as fichas do livro pelas fontes: nomes (Tormenta20 16 vermelho), rótulos e habilidades (negrito vermelho)."""
import re, pdfplumber, blocos

LABEL = re.compile(r'^(Iniciativa|Percepção|Defesa|Fort|Ref|Von|Pontos de Vida|Pontos de Mana|Deslocamento|Corpo a Corpo|À Distância|'
                   r'For|Des|Con|Int|Sab|Car|Perícias|Equipamento|Tesouro|Magias)\b')
MINUSC = {'de', 'da', 'do', 'das', 'dos', 'e', 'o', 'a'}

def titulo(s):
    return ' '.join(w.lower() if i and w.lower().strip(',') in MINUSC else w[:1].upper() + w[1:] for i, w in enumerate(s.split()))

def cor(w):
    c = tuple(round(float(x), 2) for x in (w['non_stroking_color'] or ()))
    if c[:1] == (0.0,) and set(c) <= {0.0}: return 'preto'
    if len(c) == 3 and c[0] > .6 and c[1] < .3: return 'verm'
    return 'outra'

def linhas(pdf, path, n):
    pg = pdf.pages[n - 1]
    ws = pg.extract_words(extra_attrs=['fontname', 'size', 'non_stroking_color'], x_tolerance=1.5)
    ws = [w for w in ws if w['top'] < pg.height - 30 and (
          ('SourceSans' in w['fontname'] and 8.5 < w['size'] < 9.6 and cor(w) != 'outra') or
          ('Tormenta20' in w['fontname'] and (13 < w['size'] <= 15.2 or (15.2 < w['size'] < 22 and cor(w) == 'verm'))))]
    mid = blocos.calha(path, n)
    for col in (0, 1):
        rows = []
        for w in sorted((w for w in ws if (w['x0'] >= mid) == bool(col)), key=lambda w: (w['top'], w['x0'])):
            if rows and abs(w['top'] - rows[-1][0]['top']) < 3: rows[-1].append(w)
            else: rows.append([w])
        for r in rows: yield sorted(r, key=lambda w: w['x0'])

def fichas(path, a, b):
    out, cur = [], None
    with pdfplumber.open(path) as pdf:
        for n in range(a, b + 1):
            for r in linhas(pdf, path, n):
                nome = ' '.join(w['text'] for w in r if 'Tormenta20' in w['fontname'] and w['size'] > 15.2)
                nd = ' '.join(w['text'] for w in r if 'Tormenta20' in w['fontname'] and w['size'] <= 15.2)
                corpo = [w for w in r if 'SourceSans' in w['fontname']]
                if nome:
                    if cur and not cur['linhas'] and cur['pag'] == n and 0 <= r[0]['top'] - cur['top'] < 45:
                        cur['nome'] += ' ' + nome; cur['top'] = r[0]['top']
                    else:
                        cur = {'top': r[0]['top'], 'nome': nome, 'nd': None, 'pag': n, 'linhas': [], 'rotulos': [], 'fim': False}; out.append(cur)
                if nd and cur: cur['nd'] = (re.search(r'ND\s*(\S+)', nd) or [None, cur['nd']])[1]
                if not corpo or not cur or cur['fim'] or cur['nd'] is None: continue
                texto = ' '.join(w['text'] for w in corpo)
                # trechos vermelhos consecutivos = rótulo ou nome de habilidade
                seg = []
                for w in corpo:
                    v = cor(w) == 'verm'
                    if v and seg and seg[-1][0]: seg[-1][1].append(w['text'])
                    else: seg.append([v, [w['text']]])
                idx = len(cur['linhas'])
                if seg[0][0]: cur['rotulos'].append((idx, ' '.join(seg[0][1])))
                cur['linhas'].append(texto)
                t = next((i for i, l in cur['rotulos'] if False), None)
                if 'Tesouro' in ' '.join(cur['linhas'][-3:]) and texto.endswith('.') and re.search(r'Tesouro[^.]*\.$', ' '.join(cur['linhas'][-3:])):
                    cur['fim'] = True
    out = [c for c in out if c['nd'] and c['linhas']]
    for c in out: c['nome'] = titulo(c['nome'])
    return out

def junta(ls):
    s = ''
    for l in (x.strip() for x in ls):
        if s.endswith('-') and l[:1].islower(): s = s[:-1] + l
        else: s = (s + ' ' + l).strip()
    return s

def habilidades(c):
    """[(cabeçalho, corpo)] das habilidades, na ordem do bloco."""
    res = []; rot = c['rotulos']
    k = 0; juntos = []
    for i, nome in rot:
        if nome == 'souro': continue
        if juntos and i == juntos[-1][0] + 1 and (juntos[-1][1].endswith('-') or juntos[-1][1].count('(') > juntos[-1][1].count(')')):
            a = juntos[-1][1]; juntos[-1] = (juntos[-1][0], a[:-1] + nome if a.endswith('-') else a + ' ' + nome)
        else: juntos.append((i, nome))
    rot = juntos
    for k, (i, nome) in enumerate(rot):
        if LABEL.match(nome): continue
        fim = rot[k + 1][0] if k + 1 < len(rot) else len(c['linhas'])
        txt = junta(c['linhas'][i:fim])
        nome = re.sub(r'\s+', ' ', nome)
        res.append((nome, txt[len(nome):].strip()))
    return res
