#!/usr/bin/env python3
"""Ajustes sobre os documentos gerados, conferidos no livro. Os geradores chamam ajusta_ator/ajusta_item;
rodar este arquivo aplica os mesmos ajustes em packs-src (pode repetir sem efeito).
Uso: python scripts/dev/ajustes.py"""
import json, re
from pathlib import Path

INT_NULA = {'Armário Animado', 'Baú Animado', 'Corrente Animada', 'Sathane, o Golem Inquisitivo', 'Enxame de Azgher'}
HIT = 'Hit, a Guardiã de Nimb'

def ajusta_ator(a):
    s = a['system']; d = s['detalhes']
    # mortos-vivos: o parser guardava o tipo no campo raça
    if d.get('raca') == 'Morto-vivo': d['tipo'] = 'mor'
    # "Int —" no livro (atributo nulo): marca lida pelo módulo Correções T20
    if a['name'] in INT_NULA: a.setdefault('flags', {}).setdefault('tormenta20-correcoes', {})['intNula'] = True
    # texto de habilidade que escapou para o campo de ataques
    armas = {i['name'].lower() for i in a['items'] if i['type'] == 'arma'}
    habs = [i['name'] for i in a['items'] if i['type'] == 'poder' and i['name'].lower() not in armas]
    for k in ('ataquescac', 'ataquesad'):
        t = d.get(k) or ''
        pos = [m.start() for h in habs for m in re.finditer(r'(?<=\.)\s+' + re.escape(h), t, re.I)]
        if pos: d[k] = t[:min(pos)]
    # asterisco = magia com CD maior (Karlya: encantamento; Sereia: encantamento e ilusão), +2
    for i in a['items']:
        if i['type'] == 'magia' and i['name'].endswith('*'):
            i['name'] = i['name'].rstrip('*')
            r = i['system'].setdefault('resistencia', {}); r['bonus'] = 2
    # Hit: o livro usa um símbolo "??" no dano, definido por 1d20
    if a['name'] == HIT:
        d['ataquescac'] = 'Genkotsu +54 (??d6+??).'
        for i in a['items']:
            if i['name'] == 'Realidade Alternativa':
                i['system']['description']['value'] = ('<p>Quando Hit ataca com seu genkotsu, role 1d20 e use o resultado '
                    'como o valor de ??. Rolar: [[/r 1d20]]</p>')
            if i['name'] == 'Genkotsu' and i['type'] == 'arma':
                i['system']['description']['value'] = ('<p>Dano ??d6+??. Role [[/r 1d20]] para definir ?? e depois role '
                    'o dano (veja Realidade Alternativa).</p>')
                for r in i['system']['rolls']:
                    r['parts'] = [['' if v is None else v for v in p] for p in r['parts']]

def ajusta_item(item):
    """Ameaçadora duplica a faixa de crítico; o efeito do sistema dobrava o número da margem."""
    if item.get('type') != 'arma': return
    margem = int(item['system'].get('criticoM') or 20)
    for e in item.get('effects', []):
        if e['name'] != 'Ameaçadora': continue
        for c in e['system']['changes']:
            if c['key'] == 'criticoM' and c['type'] == 'multiply':
                c.update({'type': 'add', 'value': margem - 21})

if __name__ == '__main__':
    src = Path(__file__).resolve().parent.parent.parent / 'packs-src'
    for pack, indent in (('aventuras', 1), ('recompensas', 2)):
        for f in sorted((src / pack).glob('*.json')):
            antes = f.read_text(encoding='utf-8'); doc = json.loads(antes)
            if pack == 'aventuras':
                for a in doc['actors']: ajusta_ator(a)
            else:
                ajusta_item(doc)
            depois = json.dumps(doc, ensure_ascii=False, indent=indent)
            if json.loads(antes) != doc: f.write_text(depois, encoding='utf-8'); print('ajustado', f.name)
