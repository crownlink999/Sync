#!/usr/bin/env python3
"""Well Status -> data/wellstatus.json (вкладка «Скважины» приложения «Основные сводки»).

Запуск:  python3 tools/build_wellstatus.py <Well_Status_*.xlsx> [out=data/wellstatus.json]

Листы файла:
  TOTAL WELLS      - по строке на скважину (признак реальной скважины: колонка A = 1); остальное - итоги по ГЗУ
  Сводная таблица  - суточная история по объектам с 2013 г. (Qж, Qн, обводнённость, Ндин) + отклонение Qн от техрежима
  гориз скв / ЗБС  - списки горизонтальных скважин и зарезок боковых стволов (только пометка)
"""
import sys, re, json, datetime as dt, collections
import openpyxl
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import wshist

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else 'data/wellstatus.json'

wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
ws = wb['TOTAL WELLS']


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None


def rnd(v, n=1):
    v = num(v)
    if v is None:
        return None
    v = round(v, n)
    return int(v) if v == int(v) else v      # 22.0 -> 22 (короче JSON)


def dte(v):
    """дата или None (в файле пустая дата = время 00:00:00 или 1899)"""
    if isinstance(v, dt.datetime) and v.year >= 2000:
        return v.date()
    return None


def txt(v):
    if v is None:
        return ''
    s = re.sub(r'\s+', ' ', str(v)).strip()
    s = re.sub(r'[一-鿿（）、，：；·]+', '', s).strip()
    return '' if s == '0' else s


# дата среза
rep_date = ws['A1'].value
if not isinstance(rep_date, dt.datetime):
    raise SystemExit('TOTAL WELLS!A1 не дата')
REP = rep_date.date()

# ---- горизонтальные и ЗБС ----
def well_ids(name):
    s = set()
    try:
        for r in wb[name].iter_rows(min_row=2, max_col=3, values_only=True):
            if r[2] not in (None, '', 0):
                s.add(str(r[2]).strip().replace('.0', ''))
    except KeyError:
        pass
    return s
HZ, ZBS = well_ids('гориз скв'), well_ids('ЗБС')

# ---- статусы ----
def categorize(st):
    s = st.lower().strip()
    if not s or s == '0':
        return 'other', None
    flag = None
    if 'проп' in s:
        flag = 'leak'            # работает с пропуском (клапан / НКТ)
    if 'низ' in s and 'эфф' in s:
        flag = 'loweff'          # ВН с низкой эффективностью насоса
    if s.startswith('п.э') or s.startswith('п. э'):
        return 'pe', flag        # периодическая эксплуатация
    if s.startswith('бездейств'):
        return 'idle', flag
    if s.startswith(('опрс', 'прс', 'окрс', 'крс', 'кву', 'ож.', 'птос', 'рпл', 'свабир')):
        return 'rep', flag       # ремонт / ожидание ремонта / исследования
    if s.startswith('обводнен'):
        return 'wet', flag
    if s.startswith(('рег', 'контрол')):
        return 'reg', flag
    if any(k in s for k in ('работает', 'раб.', 'раб ', 'винтовой', 'фонтан')) or s.startswith(('ск ', 'сау', 'лпшн', 'вн ')):
        return 'work', flag
    return 'other', flag


NUMTOK = re.compile(r'^\d+(?:[.,]\d+)?$')


def hist(s, keep):
    """числа из текстовой истории замеров ('2026,А,29,29,68внс60↑70,29...'): только чистые числа, без годов"""
    if not isinstance(s, str):
        return []
    out = []
    for t in s.split(','):
        t = t.strip()
        if NUMTOK.match(t):
            v = float(t.replace(',', '.'))
            if t.isdigit() and 1990 <= v <= 2100:
                continue
            out.append(int(v) if v == int(v) else round(v, 1))
    return out[-keep:]



def _val_at(ds, day, back=10):
    """значение ряда на дату: среднее до 2 последних замеров не позже day (если не старше back суток)"""
    xs = [(d, r['v']) for d, r in ds if d <= day and r['v'] is not None]
    if not xs or (day - xs[-1][0]).days > back:
        return None
    v = [x[1] for x in xs[-2:]]
    return round(sum(v) / len(v), 1)


def cmp_periods(dq, dw):
    """Qж и % обводнённости: сейчас и на начало периодов (7 сут, 30 сут, начало месяца)"""
    import datetime as dt
    out = {}
    for k, day in (('n', REP), ('d7', REP - dt.timedelta(days=7)), ('d30', REP - dt.timedelta(days=30)), ('m', REP.replace(day=1) - dt.timedelta(days=1))):
        out[k] = [_val_at(dq, day), _val_at(dw, day, 45)]
    return out


# ---- «досье скважины»: длинные ряды % обводнённости / Qж / Ндин + события + тексты Well Status ----
CARD_BASE = REP - dt.timedelta(days=730)
CARD = {}
CELLS = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0])     # ячейка -> [скв., Σq·w, Σq, Σqн, работающих]
_JUNK = re.compile(r'^[\d./\s?г]+$|^[ЯФМАИСОНД]$|^и$', re.I)
_LAB = re.compile(r'^(\d{4,6})\s*мг/л$', re.I)


def _off(d):
    return (d - CARD_BASE).days


def card_series(raw, lo, hi, keep):
    d = wshist.to_dates(wshist.parse(raw, REP))
    pts = {}
    for x, rr in d:
        if x >= CARD_BASE and x <= REP and lo <= rr['v'] <= hi:
            pts[x] = rr['v']
    ks = sorted(pts)[-keep:]
    return d, ks, pts


def pack(ks, pts):
    if not ks:
        return None
    v = [pts[k] for k in ks]
    v = [int(x) if x == int(x) else round(x, 1) for x in v]
    dl = [_off(ks[0])] + [(ks[i] - ks[i - 1]).days for i in range(1, len(ks))]
    return {'d': dl, 'v': v}


def build_card(r, w):
    out, evs = {}, []
    for key, idx, lo, hi, keep in (('q', 41, 0.5, 3000, 100), ('wc', 38, 0, 100, 400), ('nd', 35, 1, 4000, 400)):
        d, ks, pts = card_series(r[idx], lo, hi, keep)
        pk = pack(ks, pts)
        if pk:
            out[key] = pk
        for x, rr in d:
            if x < CARD_BASE or x > REP:
                continue
            for e in rr['ev']:
                e = e.strip()
                if not e or _JUNK.match(e) or e in ('0', '0.0'):
                    continue
                m = _LAB.match(e)
                e = 'мг/л:' + m.group(1) if m else e[:48]
                nk = re.sub(r'\s+', '', e.lower())
                if any(nk == k2 and abs(_off(x) - o2) <= 25 for o2, _, k2 in evs):
                    continue
                evs.append((_off(x), e, nk))
    if evs:
        out['ev'] = [[o, e] for o, e, _ in sorted(evs)][-40:]
    for k, i, n in (('g', 66, 300), ('z', 85, 200), ('p', 92, 120)):
        t = txt(r[i])
        if t and t != '0':
            out[k] = t[:n]
    c = r[90]
    if isinstance(c, (int, float)) and c:
        out['c'] = int(c)
    g = txt(r[47])
    if g and g != '0':
        gd = dte(r[46])
        out['gs'] = [gd.isoformat() if gd else '', g[:300]]
    k = txt(r[56])
    if k and k != '0':
        out['k'] = ('…' + k[-380:]) if len(k) > 380 else k
    return out


wells = []
WH = {}
for r in ws.iter_rows(min_row=5, max_col=95, values_only=True):
    if r[0] != 1 or r[3] in (None, ''):
        continue
    wid = str(r[3]).strip().replace('.0', '')
    st = txt(r[4])
    cat, flag = categorize(st)
    eff = num(r[27])
    if eff is not None and eff <= 1.5:
        eff *= 100
    dq, dd, wo = dte(r[30]), dte(r[31]), dte(r[28])
    w = {
        'id': wid, 'a': str(r[1] or ''), 't': txt(r[2]), 'st': st, 'c': cat, 'g': txt(r[5]),
        'q': rnd(r[6]), 'n': rnd(r[7], 2), 'w': rnd(r[8], 0), 'ht': rnd(r[10], 0), 'tp': rnd(r[11]), 'cp': rnd(r[12]),
        'dl': rnd(r[13], 0), 'pd': rnd(r[18], 0), 'zn': txt(r[21]), 'pm': txt(r[22]), 'pj': txt(r[23]),
        'rpm': rnd(r[24], 1), 'sl': rnd(r[25], 1), 'th': rnd(r[26], 0), 'ef': rnd(eff, 0),
        'wo': wo.isoformat() if wo else None,
        'dq': dq.isoformat() if dq else None, 'dd': dd.isoformat() if dd else None,
        'sb': rnd(r[34], 0), 'hr': rnd(r[64], 0),
        'pq': rnd(r[67]), 'pn': rnd(r[68], 2), 'pw': rnd(r[69], 0),
        'inf': txt(r[85]), 'nip': txt(r[65]).replace('NIPI_', '').replace('_Part', ''),
        'rp': int(r[94]) if isinstance(r[94], (int, float)) else 0,
        'hq': hist(r[41], 24), 'hd': hist(r[35], 10), 'hw': hist(r[38], 10),
    }
    if flag:
        w['fl'] = flag
    if wid in HZ:
        w['hz'] = 1
    if wid in ZBS:
        w['zbs'] = 1
    # возраст замеров
    w['lq'] = (REP - dq).days if dq else None
    w['ld'] = (REP - dd).days if dd else None
    if cat in ('work', 'pe', 'reg', 'wet', 'rep'):
        dated = wshist.to_dates(wshist.parse(r[41]))
        if dated and (REP - dated[-1][0]).days <= 40:
            an = wshist.analyze(dated, REP, w.get('w'))
            if an:
                w['an'] = an
            last = dated[-60:]
            ev = [[d.strftime('%d.%m'), e[:70]] for d, rr in dated[-120:] for e in rr['ev']][-14:]
            hdn = wshist.to_dates(wshist.parse(r[35]))[-14:]
            hwc_all = wshist.to_dates(wshist.parse(r[38]))
            hwc = hwc_all[-14:]
            w['cm'] = cmp_periods(dated, hwc_all)
            WH[wid] = {'e': last[-1][0].isoformat(), 'q': [int(x['v']) if x['v'] == int(x['v']) else x['v'] for _, x in last],
                       'ev': ev, 'nd': [x['v'] for _, x in hdn], 'wc': [x['v'] for _, x in hwc]}
    cd = build_card(r, w)
    if cd:
        CARD[wid] = cd
    if cd.get('c'):
        cc = CELLS[cd['c']]
        cc[0] += 1
        if cat in ('work', 'pe', 'reg', 'wet') and w.get('q') and w.get('w') is not None:
            cc[1] += w['q'] * w['w']; cc[2] += w['q']; cc[3] += (w.get('n') or 0); cc[4] += 1
    wells.append(w)

# ---- суточная история (Сводная таблица) ----
OBJ = [('Общий', 1), ('12 ввг', 6), ('12А ввг', 10), ('33 птв', 14), ('34 птв', 18), ('16 птв', 22), ('27 птв', 26),
       ('30 птв', 30), ('30А птв', 34), ('31 птв', 38), ('32 птв', 42)]
SHOP = [('ЦДН-1', 84), ('ЦДН-2', 87), ('ЦДН-3', 90)]
DEV0 = 68   # колонки 69..78 (0-based 68..77): откл. Qн от техрежима по 10 объектам
wsv = wb['Сводная таблица']
hdr = list(wsv.iter_rows(min_row=1, max_row=1, max_col=127, values_only=True))[0]
rows = []
for r in wsv.iter_rows(min_row=5, max_col=127, values_only=True):
    d0 = r[0]
    if isinstance(d0, dt.datetime) and r[1] is not None:
        rows.append(r)
dates = [r[0].date() for r in rows]
if dates:
    print('Сводная таблица: %s .. %s, строк %d' % (dates[0], dates[-1], len(dates)))


def cells(r, c):
    return [rnd(r[c], 1), rnd(r[c + 1], 1), rnd(r[c + 2], 1), rnd(r[c + 3], 0)]   # Qж, Qн, %, Ндин


# дневные (последние 400 дней)
LAST = 400
sel = list(zip(dates, rows))[-LAST:]
daily = {'d': [d.isoformat() for d, _ in sel],
         'fact': [rnd(r[5], 1) for _, r in sel],             # «Добыча факт» (т/сут по сводке)
         'obj': {nm: [cells(r, c) for _, r in sel] for nm, c in OBJ},
         'dev': {OBJ[i + 1][0]: [rnd(r[DEV0 + i], 1) for _, r in sel] for i in range(10)},
         # по цехам: столбцы CG–CO листа «Сводная таблица» (Qж замер, Qн, % обводнённости) — ЦДН-1 CG..CI, ЦДН-2 CJ..CL, ЦДН-3 CM..CO
         'shop': {nm: [[rnd(r[c], 1), rnd(r[c + 1], 1), rnd(r[c + 2], 1)] for _, r in sel] for nm, c in SHOP}}
# помесячные средние за всю историю (Общий)
mon = collections.OrderedDict()
for d, r in zip(dates, rows):
    k = d.strftime('%Y-%m')
    m = mon.setdefault(k, [[], [], [], [], []])
    for i, c in enumerate((1, 2, 3, 4)):
        v = num(r[c])
        if v is not None:
            m[i].append(v)
    v = num(r[5])
    if v:
        m[4].append(v)
mean = lambda a: round(sum(a) / len(a), 1) if a else None
monthly = {'m': list(mon.keys()), 'qj': [mean(v[0]) for v in mon.values()], 'qn': [mean(v[1]) for v in mon.values()],
           'wc': [mean(v[2]) for v in mon.values()], 'nd': [mean(v[3]) for v in mon.values()], 'fact': [mean(v[4]) for v in mon.values()]}

# по годам / объектам (все годы): средние Qж, Qн, % обв., Ндин
yearly = {}
for nm, c in OBJ:
    yy = {}
    for d, r in zip(dates, rows):
        a = yy.setdefault(d.year, [[], [], [], []])
        for i in range(4):
            v = num(r[c + i])
            if v is not None and (i != 3 or v > 0):
                a[i].append(v)
    yearly[nm] = {str(y): [mean(x) for x in a] + [len(a[0])] for y, a in yy.items()}

D = {'meta': {'date': REP.isoformat(), 'src': SRC.replace('\\', '/').split('/')[-1], 'n': len(wells)},
     'wells': wells, 'daily': daily, 'monthly': monthly, 'yearly': yearly}
json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
import os
json.dump({'meta': {'date': REP.isoformat()}, 'w': WH}, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'wellhist.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump({'meta': {'date': REP.isoformat(), 'b': CARD_BASE.isoformat(),
                    'cells': {str(k): [v[0], round(v[1] / v[2], 1) if v[2] else None, round(v[3], 1), v[4]] for k, v in CELLS.items()}},
           'w': CARD}, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'wellcard.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('wellcard: %d скв.' % len(CARD))

# ---- самопроверка: итоги должны совпасть со строкой «текущий» Сводной таблицы ----
tot_q = sum(w['q'] or 0 for w in wells)
tot_n = sum(w['n'] or 0 for w in wells)
cur = list(wsv.iter_rows(min_row=1, max_row=1, max_col=5, values_only=True))[0]
print('Дата среза:', REP, '| скважин:', len(wells))
print('Σ Qж по скважинам %.1f  (Сводная «текущий»: %.1f)' % (tot_q, cur[1] or 0))
print('Σ Qн по скважинам %.1f  (Сводная «текущий»: %.1f)' % (tot_n, cur[2] or 0))
print('по категориям:', dict(collections.Counter(w['c'] for w in wells)))
ok = abs(tot_q - (cur[1] or 0)) < 5 and abs(tot_n - (cur[2] or 0)) < 5
print('СВЕРКА:', 'OK' if ok else 'РАСХОЖДЕНИЕ!')
# ---- прибрежка (12А ВВГ, метка «Участок по НИПИ») из Well Status: обновляет data/coast.json ----
def update_coast():
    cp = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'coast.json')
    if not os.path.exists(cp):
        return
    C = json.load(open(cp, encoding='utf-8'))
    cw = [w for w in wells if w.get('nip') == 'Western_costal']
    if len(cw) < 30:
        return
    day = REP.isoformat()
    byid = {w['id']: w for w in C['wells']}
    for w in cw:
        c = byid.get(w['id'])
        if not c:
            c = {'id': w['id'], 'g': '12а ввг', 'pl': None}
            C['wells'].append(c); C['hist'][w['id']] = []
        for k, s in (('q', 'q'), ('n', 'n'), ('w', 'w'), ('nd', 'dl'), ('rpm', 'rpm'), ('pump', 'pm'), ('st', 'st')):
            if w.get(s) is not None:
                c[k] = w[s]
    if day > C['asof']:
        last = dt.date.fromisoformat(C['asof'])
        # недостающие дни: история скважин из WS (по дате), иначе перенос последнего значения
        cur = {w['id']: w for w in cw}
        hq = {}
        for r in ws.iter_rows(min_row=5, max_col=95, values_only=True):
            if r[0] == 1 and str(r[3]).strip().replace('.0', '') in cur and txt(r[65]).startswith('NIPI_Western'):
                e = dte(r[30])
                if e:
                    hq[str(r[3]).strip().replace('.0', '')] = {d.isoformat(): x['v'] for d, x in wshist.to_dates(wshist.parse(r[41], e))}
        d = last + dt.timedelta(days=1)
        while d <= REP:
            ds = d.isoformat()
            tq = tn = ndv = 0; nn = 0; cnt = 0
            for c in C['wells']:
                h = C['hist'].setdefault(c['id'], [])
                prev = h[-1] if h else [None] * 13
                if ds == day:
                    q, n, wc, nd = c.get('q'), c.get('n'), c.get('w'), c.get('nd')
                else:
                    q = hq.get(c['id'], {}).get(ds, prev[1])
                    wc, nd = prev[3], prev[7]
                    n = round(q * (1 - (wc or 0) / 100) * 0.939, 3) if q is not None else prev[2]
                row = list(prev); row[0] = ds; row[1] = q; row[2] = n; row[3] = wc; row[7] = nd; row[12] = ''
                if ds == day:
                    row[10] = c.get('rpm', row[10])
                h.append(row)
                tq += q if isinstance(q, (int, float)) else 0; tn += n if isinstance(n, (int, float)) else 0
                if isinstance(nd, (int, float)) and nd:
                    ndv += nd; nn += 1
                if isinstance(q, (int, float)) and q > 0:
                    cnt += 1
            pl = C['dyn'][-1].get('pl') if C['dyn'] else None
            C['dyn'].append({'d': ds, 'pl': pl, 'q': round(tq, 1), 'n': round(tn, 3),
                             'w': round((1 - tn / tq / 0.939) * 100, 3) if tq else None,
                             'nd': round(ndv / nn, 3) if nn else None, 'c': cnt, 'note': ''})
            d += dt.timedelta(days=1)
        C['asof'] = day
    json.dump(C, open(cp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('прибрежка из Well Status: %d скв., на %s' % (len(cw), C['asof']))

update_coast()
sys.exit(0 if ok else 3)

