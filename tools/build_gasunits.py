# -*- coding: utf-8 -*-
"""Газ_БӨЦ_2026ж.xlsx (Лист1) -> data/gasunits.json : суточный расход газа по каждому котлу (м³)"""
import sys, json, re, datetime as dt
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, data_only=True)
ws = wb[wb.sheetnames[0]]
hdr = [(c.value if c.value is not None else '') for c in ws[3]]


def norm(h):
    h = str(h).strip().replace('C', 'С').replace(' ', ' ')       # латинская C -> кириллическая
    m = re.match(r'^МПГУ-23/(\d+)$', h)
    if m: return ('МПГУ-23т', int(m.group(1)))
    m = re.match(r'^МПГУ-(\d+)$', h)
    if m: return ('МПГУ-11тн', int(m.group(1)))
    m = re.match(r'^СПГУ-(\d+)$', h)
    if m: return ('СПГУ-18тн', int(m.group(1)))
    return None


def blk(ci):
    return 'ППГ' if ci <= 16 else ('№2' if 23 <= ci <= 35 else '№3' if 40 <= ci <= 52 else '')


cols = {}
for ci, h in enumerate(hdr):
    k = norm(h)
    if k:
        cols.setdefault(k, []).append(ci)
rows = {}
for r in range(4, ws.max_row + 1):
    d = ws.cell(r, 1).value
    if isinstance(d, dt.datetime):
        rows[d.date()] = r
# последний день, где есть расход по котлам
def has(r):
    return any(isinstance(ws.cell(r, ci + 1).value, (int, float)) and ws.cell(r, ci + 1).value > 0 for cs in cols.values() for ci in cs)
days = sorted(d for d, r in rows.items() if has(r))
d0, d1 = days[0], days[-1]
span = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
units = []
for (kind, n), cs in sorted(cols.items(), key=lambda x: ({'МПГУ-23т': 0, 'МПГУ-11тн': 1, 'СПГУ-18тн': 2}[x[0][0]], x[0][1])):
    v = []
    for d in span:
        r = rows.get(d)
        x = None
        if r:
            for ci in cs:                       # 23/3, 23/4 есть дважды: берём заполненный столбец
                val = ws.cell(r, ci + 1).value
                if isinstance(val, (int, float)) and (val or x is None):
                    x = float(val) if not x else x
        v.append(None if x is None else round(x))
    bl = blk(max(cs, key=lambda c: 1 if blk(c) else 0))
    units.append({'id': '%s №%d' % (kind, n), 'k': kind, 'n': n, 'b': blk(cs[-1]), 'v': v})
out = {'year': d0.year, 'd0': d0.isoformat(), 'asof': d1.isoformat(), 'units': units}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('котлов', len(units), d0, d1, 'суммарный расход последнего дня', sum((u['v'][-1] or 0) for u in units))
