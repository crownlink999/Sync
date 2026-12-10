# -*- coding: utf-8 -*-
"""Сводка по участкам (xlsx) -> data/sections.json
листы-ряды: west, east, north, center VVG, center PTV-2, center PTV-3, 'Прибрежка динамика'
каждый: строка-заголовок (col B = «Добывающий фонд»), далее суточные строки (col A = дата)."""
import sys, json, datetime as dt, re
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
SINCE = dt.date(2026, 1, 1)
SECS = [('west', 'west', 'Западный'), ('east', 'east', 'Восточный'), ('north', 'north', 'Северный'),
        ('vvg', 'center VVG', 'Центр ВВГ'), ('ptv2', 'center PTV-2', 'Центр ПТВ-2'), ('ptv3', 'center PTV-3', 'Центр ПТВ-3'),
        ('coast', 'Прибрежка динамика', 'Прибрежная зона')]


def num(v):
    if v is None or v == '':
        return None
    try:
        x = float(v)
        return x if x == x else None
    except Exception:
        return None


def keymap(hdr):
    """заголовок -> {индекс: ключ}"""
    m = {}
    obj = None
    inj = False
    for i, h in enumerate(hdr):
        s = str(h or '').strip().lower()
        if not s:
            continue
        if i == 1 or s.startswith('добывающий'):
            m[i] = 'fd'; continue
        if s.startswith('работающий фонд') and not inj and obj is None and i <= 3:
            m[i] = 'wk'; continue
        if s.startswith('жидк/total'):
            m[i] = 'q'; continue
        if s.startswith('oil'):
            m[i] = 'n'; continue
        if s.startswith('wc'):
            m[i] = 'w'; continue
        mo = re.match(r'^(i{1,3}|iv)\s*объект', s)
        if mo:
            obj = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4}[mo.group(1)]; inj = False; continue
        if s.startswith('нагнетательный'):
            inj = True; obj = None; m[i] = 'if'; continue
        if obj and not inj:
            if s.startswith('раб'): m[i] = 'o%dk' % obj
            elif s.startswith('жидк'): m[i] = 'o%dq' % obj
            elif s.startswith('нефть'): m[i] = 'o%dn' % obj
            elif s.startswith('обв'): m[i] = 'o%dw' % obj
            continue
        if inj:
            if s.startswith('общий фонд внс'): m[i] = 'ivs'
            elif s.startswith('общий фонд пнс'): m[i] = 'ips'
            elif s.startswith('работающий фонд внс'): m[i] = 'iwv'
            elif s.startswith('работающий фонд пнс'): m[i] = 'iwp'
            elif s.startswith('работающий фонд'): m[i] = 'iw'
            elif s.startswith('q inj (water)') or s.startswith('закачка воды'): m[i] = 'qw'
            elif s.startswith('q inj steam') or s.startswith('закачка пара'): m[i] = 'qs'
    return m


wb = openpyxl.load_workbook(SRC, data_only=True, read_only=True)
out = {'secs': []}
alld = set()
for sid, sh, nm in SECS:
    if sh not in wb.sheetnames:
        continue
    rows = list(wb[sh].iter_rows(max_col=45, values_only=True))
    hi = next((i for i, r in enumerate(rows) if r[1] and str(r[1]).strip().lower().startswith('добывающий')), None)
    if hi is None:
        continue
    km = keymap(rows[hi])
    ser = {}
    for r in rows:
        d0 = r[0]
        if not isinstance(d0, dt.datetime) or d0.date() < SINCE:
            continue
        rec = {k: num(r[i]) for i, k in km.items() if i < len(r)}
        if not rec.get('q') and not rec.get('wk'):
            continue      # будущие/пустые строки
        ser[d0.date()] = rec
    if not ser:
        continue
    ds = sorted(ser)
    keys = sorted({k for r in ser.values() for k in r if any(ser[d].get(k) is not None for d in ds)})
    out['secs'].append({'id': sid, 'name': nm, 'start': ds[0].isoformat(), 'end': ds[-1].isoformat(),
                        'd': [d.isoformat() for d in ds],
                        'v': {k: [None if ser[d].get(k) is None else round(ser[d][k], 3) for d in ds] for k in keys}})
    alld.add(ds[-1])
out['asof'] = max(alld).isoformat() if alld else None
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for s in out['secs']:
    print(s['id'], s['start'], s['end'], len(s['d']), sorted(s['v']))
