"""Extrai blocos de estatística de criaturas dos PDFs das revistas (requer poppler/pdftotext).
Uso interno: python statblocks.py <pdf> <pagina_inicial> <pagina_final>  -> imprime os blocos encontrados."""
import re, subprocess, sys, unicodedata

def crop(pdf, p, x, w, y=0, h=780):
    return subprocess.run(['pdftotext','-f',str(p),'-l',str(p),'-layout','-x',str(int(x)),'-y',str(int(y)),
        '-W',str(int(w)),'-H',str(int(h)),'-nopgbrk',pdf,'-'],capture_output=True).stdout.decode('utf-8','ignore')

def page_size(pdf, p):
    o = subprocess.run(['pdfinfo','-f',str(p),'-l',str(p),pdf],capture_output=True).stdout.decode()
    m = re.search(r'Page\s+%d size:\s+([\d.]+) x ([\d.]+)' % p, o)
    return float(m.group(1)), float(m.group(2))

def columns(pdf, p):
    W, H = page_size(pdf, p)
    out = []
    for x in (0, W/2):
        L = [l.rstrip() for l in crop(pdf, p, x, W/2, 0, H).split('\n')]
        out.append([l for l in L if l.strip()])
    return out   # [coluna esquerda, coluna direita]

HEAD = re.compile(r'^\s*(?:(?P<name>[^\n]{1,60}?)\s{2,})?ND\s+(?P<nd>\d+(?:/\d+)?|S\+?)(?:\s{2,}\S.*)?\s*$')

LABELS = re.compile(r'^\s*(INICIATIVA|DEFESA|PONTOS DE|DESLOCAMENTO|CORPO A CORPO|À DISTÂNCIA|FOR\s+[-—–\d]|PERÍCIAS|EQUIPAMENTO|TESOURO|MAGIAS|•)', re.I)

def blocks(pdf, p0, p1):
    """Devolve lista de (pagina, nome, nd, linhas_do_bloco), lendo coluna esquerda e direita de cada página.
    O bloco termina em TESOURO (ou, sem TESOURO, quando o texto narrativo recomeça depois de PERÍCIAS/EQUIPAMENTO)."""
    flat = []
    for p in range(p0, p1 + 1):
        try:
            for c in columns(pdf, p):
                flat += [(p, l) for l in c]
        except Exception:
            break
    res = []
    n = len(flat)
    for i, (p, l) in enumerate(flat):
        m = HEAD.match(l)
        if not m:
            continue
        lines = [l]
        k = i + 1
        seen_attr = False
        while k < n and len(lines) < 170:
            cur = flat[k][1]
            if HEAD.match(cur):
                break
            if re.match(r'^\s*FOR\s+[-—–\d]', cur, re.I):
                seen_attr = True
            elif seen_attr and not LABELS.match(cur) and re.match(r'^\s*[A-ZÀ-Ú][a-zà-ú]', cur) and re.search(r'[.)]\s*$', lines[-1]):
                break                               # voltou o texto narrativo
            lines.append(cur)
            if 'TESOURO' in cur:
                if not cur.rstrip().endswith('.') and k + 1 < n:
                    lines.append(flat[k + 1][1])
                break
            k += 1
        res.append((p, (m.group('name') or '').strip(), m.group('nd'), lines))
    return res

if __name__ == '__main__':
    pdf, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    for p, n, nd, L in blocks(pdf, a, b):
        print('=' * 20, p, n, 'ND', nd, f'({len(L)} linhas)')
        for l in L: print('   ', l[:110])
