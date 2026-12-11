# -*- coding: utf-8 -*-
"""Ежемесячный отчёт «Газопотребление по счётчикам газа» -> data/gasrep.json
Свод (приход/расход по группам), Приход газа (АГРС, ГЗУ), Расход газа (по каждой печи/котлу, часы и м³ по месяцам)."""
import sys, json, re
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, data_only=True)


def num(v):
    if v is None or v == '':
        return None
    try:
        return float(v)
    except Exception:
        return None


def cl(v):
    return re.sub(r'\s+', ' ', str(v or '')).strip()


out = {'svod': [], 'prih': [], 'eq': []}
ws = wb['Свод']
for r in ws.iter_rows(min_row=3, max_col=16, values_only=True):
    if not r[1] or cl(r[1]).startswith(('Ведущий', 'АО ')):
        continue
    out['svod'].append({'c': cl(r[0]), 'n': cl(r[1]), 'u': cl(r[2]), 'v': [num(x) for x in r[3:15]]})
ws = wb['Приход газа']
sec = ''
for r in ws.iter_rows(min_row=3, max_col=15, values_only=True):
    a, b = cl(r[0]), cl(r[1])
    if not b or b.startswith('Наименование'):
        continue
    if re.match(r'^\d+\.$', a):
        sec = b; out['prih'].append({'c': a, 'n': b, 'sec': 1, 'v': []}); continue
    if b.lower().startswith(('итого', 'общий итог')):
        out['prih'].append({'c': '', 'n': b, 'tot': 1, 'sec': sec, 'v': [num(x) for x in r[2:14]]}); continue
    out['prih'].append({'c': a, 'n': re.sub(r'\s*расход.*$', '', b, flags=re.I).strip(), 'sec': sec, 'v': [num(x) for x in r[2:14]]})
ws = wb['Расход газа']
sec = grp = ''
for r in ws.iter_rows(min_row=4, max_col=65, values_only=True):
    a, b = cl(r[0]), cl(r[1])
    if not b:
        continue
    if re.match(r'^\d+\.$', a):
        sec = b; grp = ''; continue
    if not a and not any(num(x) for x in r[3:8]) and not b.lower().startswith('итого'):
        grp = b; continue
    if not a:
        continue
    h = [num(r[3 + 5 * k]) for k in range(12)]
    t = [num(r[3 + 5 * k + 4]) for k in range(12)]
    if not any(t):
        continue
    out['eq'].append({'s': sec, 'g': grp, 'c': a, 'n': b, 'rate': num(r[2]), 'h': h, 't': t})
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('свод', len(out['svod']), 'приход', len(out['prih']), 'оборудование', len(out['eq']))
