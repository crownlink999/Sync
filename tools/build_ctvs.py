# -*- coding: utf-8 -*-
"""ОТЧЕТ_по_воде_ЦТВС.xlsx (листы-месяцы) -> data/ctvs.json
берём: ЦТВС (за сутки/нарастающий), счётчики общежитий/столовой, таблицу потребителей воды (поселок/промысел/коллектор).
Таблицу автоцистерн (синюю) и отопление не берём."""
import sys, json, calendar, re
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
MON = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь']
wb = openpyxl.load_workbook(SRC, data_only=True)
YEAR = None


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def clean(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


out = {'months': {}}
for mi, mn in enumerate(MON, 1):
    sh = next((n for n in wb.sheetnames if n.strip().lower() == mn), None)
    if not sh:
        continue
    ws = wb[sh]
    if YEAR is None:
        for r in range(1, 12):
            for c in range(1, 8):
                m = re.search(r'(20\d\d)', str(ws.cell(r, c).value or ''))
                if m:
                    YEAR = int(m.group(1)); break
            if YEAR: break
    nd = calendar.monthrange(YEAR or 2026, mi)[1]
    R = ws.max_row
    c0 = hdr = None
    for row in ws.iter_rows(min_row=1, max_row=R, max_col=8):
        for c in row:
            if isinstance(c.value, str) and clean(c.value).lower().startswith('место установки'):
                c0, hdr = c.column, c.row; break
        if hdr: break
    if not hdr:
        continue
    A = lambda r: clean(ws.cell(r, c0).value)
    B = lambda r: clean(ws.cell(r, c0 + 1).value).lower()
    vals = lambda r: [num(ws.cell(r, c0 + 3 + d).value) for d in range(1, nd + 1)]
    mo = {'ctvs': None, 'cum': None, 'meters': [], 'cons': []}
    for r in range(1, hdr):
        if A(r).upper().startswith('ЦТВС') and B(r).startswith('за сутки'):
            mo['ctvs'] = vals(r)
            if B(r + 1).startswith('нараст'):
                mo['cum'] = vals(r + 1)
        elif A(r).upper().startswith('ЦТВС') and B(r).startswith('нараст') and mo['ctvs'] is None:
            cu = vals(r); mo['cum'] = cu
            mo['ctvs'] = [cu[0]] + [None if (cu[i] is None or cu[i - 1] is None) else cu[i] - cu[i - 1] for i in range(1, len(cu))]
        elif B(r).startswith('показание') and A(r) and B(r + 1).startswith('за сутки'):
            mo['meters'].append({'n': A(r), 'v': vals(r + 1), 'r': vals(r)})
    r = hdr + 1
    while r <= R:
        a, b = A(r), B(r)
        if a.upper().startswith('ВСЕГО'):
            mo['cons'].append({'n': 'ВСЕГО', 'k': 'tot', 'v': vals(r)}); break
        if a and b.startswith('показание') and B(r + 1).startswith('за сутки'):
            mo['cons'].append({'n': a, 'k': 'row', 'resp': 'счётчик', 'v': vals(r + 1)}); r += 2; continue
        if a and any(x is not None for x in vals(r)):
            k = 'sum' if a.upper().startswith('ИТОГО') else 'row'
            mo['cons'].append({'n': a, 'k': k, 'resp': clean(ws.cell(r, c0 + 1).value), 'v': vals(r)})
        r += 1
    tot = next((c for c in mo['cons'] if c['k'] == 'tot'), None)
    if not tot or not any(x for x in tot['v']):
        continue
    out['months'][mi] = mo
out['year'] = YEAR
last = max(out['months']) if out['months'] else None
if last:
    t = next(c for c in out['months'][last]['cons'] if c['k'] == 'tot')['v']
    out['asof'] = '%d-%02d-%02d' % (YEAR, last, max(i for i, x in enumerate(t, 1) if x))
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('месяцев', len(out['months']), 'на', out.get('asof'))
for m, mo in out['months'].items():
    print(m, len(mo['cons']), 'ЦТВС' if mo['ctvs'] else '-', len(mo['meters']))
