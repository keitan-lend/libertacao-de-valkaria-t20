#!/usr/bin/env python3
"""Compila packs-src/<pack>/*.json em packs/<pack> (LevelDB) em Python puro, sem Node.
Uso: python scripts/build-packs.py
Gera o mesmo estado de um banco recém-criado (CURRENT, LOCK, LOG, MANIFEST-000002 e 000003.log),
que o Foundry abre e compacta sozinho. Documentos embutidos de itens (efeitos) são gravados como
chaves separadas, como o Foundry faz."""
import json, struct, shutil, sys, time
from pathlib import Path

# ---------- CRC32C (Castagnoli) mascarado, como o LevelDB usa nos registros do log ----------
_T = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0x82F63B78 if c & 1 else c >> 1
    _T.append(c)
def crc32c(data, crc=0):
    crc ^= 0xFFFFFFFF
    for b in data:
        crc = _T[(crc ^ b) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF
def mask(crc):
    return (((crc >> 15) | (crc << 17)) & 0xFFFFFFFF) + 0xA282EAD8 & 0xFFFFFFFF

def varint(n):
    out = bytearray()
    while n >= 0x80:
        out.append((n & 0x7F) | 0x80); n >>= 7
    out.append(n); return bytes(out)

class LogWriter:
    BLOCK = 32768
    def __init__(self): self.buf = bytearray(); self.off = 0
    def add(self, data):
        begin = True
        while True:
            left = self.BLOCK - self.off
            if left < 7:
                self.buf += b'\0' * left; self.off = 0
            avail = self.BLOCK - self.off - 7
            frag, data = data[:avail], data[avail:]
            end = not data
            t = 1 if (begin and end) else 2 if begin else 4 if end else 3
            body = bytes([t]) + frag
            self.buf += struct.pack('<IHB', mask(crc32c(body)), len(frag), t) + frag
            self.off += 7 + len(frag); begin = False
            if end: break

def batch(seq, entries):
    out = struct.pack('<QI', seq, len(entries))
    ob = bytearray(out)
    for k, v in entries:
        kb, vb = k.encode(), v.encode()
        ob += b'\x01' + varint(len(kb)) + kb + varint(len(vb)) + vb
    return bytes(ob)

def entries_for(doc):
    """Converte um documento de packs-src em entradas (chave, valor JSON) do LevelDB."""
    key = doc.pop('_key'); coll = key.split('!')[1]; did = key.split('!')[2]
    out = []
    if coll == 'items' and doc.get('effects'):
        ids = []
        for e in doc['effects']:
            e = dict(e); ek = e.pop('_key', f"!items.effects!{did}.{e['_id']}")
            ids.append(e['_id']); out.append((ek, json.dumps(e, ensure_ascii=False, separators=(',', ':'))))
        doc['effects'] = ids
    out.insert(0, (key, json.dumps(doc, ensure_ascii=False, separators=(',', ':'))))
    return out

def build_pack(src, dest, template):
    dest.mkdir(parents=True, exist_ok=True)
    for f in dest.iterdir():
        if f.is_file(): f.unlink()
    log = LogWriter(); seq = int(time.time()) * 1000; n = 0   # sequência baseada no tempo: builds novos sempre vencem os antigos
    for f in sorted(src.glob('*.json')):
        doc = json.loads(f.read_text(encoding='utf-8'))
        for k, v in entries_for(doc):
            log.add(batch(seq, [(k, v)])); seq += 1; n += 1
    (dest / '000003.log').write_bytes(bytes(log.buf))
    for name in ('CURRENT', 'LOCK', 'LOG', 'MANIFEST-000002'):
        shutil.copy2(template / name, dest / name)
    return n

if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    template = Path(__file__).resolve().parent / 'leveldb-template'
    for src in sorted((root / 'packs-src').iterdir()):
        if src.is_dir():
            n = build_pack(src, root / 'packs' / src.name, template)
            print(f'{src.name}: {n} entradas')
