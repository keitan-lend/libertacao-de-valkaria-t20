"""Extrai os blocos de estatística usando a calha real entre as colunas de cada página."""
import sys, re, pdfplumber, statblocks as S

def calha(pdf, p):
    with pdfplumber.open(pdf) as d:
        pg = d.pages[p - 1]
        w = [w for w in pg.extract_words(extra_attrs=['size']) if 7 < w['size'] < 12]
    hits = {x: sum(v['x0'] < x < v['x1'] for v in w) for x in range(270, 321)}
    low = min(hits.values()); free = [x for x, n in hits.items() if n == low]
    return free[len(free) // 2]

def columns(pdf, p):
    W, H = S.page_size(pdf, p); m = calha(pdf, p)
    return [[l.rstrip() for l in S.crop(pdf, p, x, w, 0, H - 30).split('\n') if l.strip()]
            for x, w in ((0, m), (m, W - m))]
S.columns = columns
