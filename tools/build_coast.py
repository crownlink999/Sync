"""Прибрежная зона (12А ВВГ): файл «Свод прибрежка» -> data/coast.json
Листы: «Свод прибрежка (12а ввг)» (текущие данные по скважинам), «Динамика» (суммарно по суткам),
по листу на скважину (суточная история: Qж, Qн, %, песок, Туст, Рбуф, Рзат, Ндин, над насосом, Рзаб, ДХ, об/мин, статус, примечание)."""
import sys, json, re, datetime as dt
import openpyxl


def num(x):
    if x is None or x == '':
        return None
    if isinstance(x, (int, float)):
        return round(float(x), 3)
    t = str(x).strip().replace(',', '.')
    try:
        return round(float(t), 3)
    except ValueError:
        return None


def txt(x):
    return re.sub(r'[ \t]+', ' ', str(x).strip()) if x not in (None, '') else ''


def events(note, year):
    """многострочное примечание «дд.мм.гг - текст» -> [[YYYY-MM-DD, текст]] (текст как в источнике)"""
    out = []
    for ln in str(note or '').replace('\r', '').split('\n'):
        ln = ln.strip()
        if not ln:
            continue
        m = re.match(r'^(\d{1,2})\.(\d{1,2})\.(\d{2,4})\s*[-–:]?\s*(.*)$', ln)
        if m:
            y = int(m.group(3)); y = y + 2000 if y < 100 else y
            try:
                out.append(['%04d-%02d-%02d' % (y, int(m.group(2)), int(m.group(1))), m.group(4).strip()])
                continue
            except ValueError:
                pass
        if out:
            out[-1][1] += ' ' + ln
        else:
            out.append(['', ln])
    return out


def main(src, dst):
    wb = openpyxl.load_workbook(src, data_only=True)
    sv = next(wb[n] for n in wb.sheetnames if n.startswith('Свод прибрежка'))
    dy = wb['Динамика']
    # --- динамика
    dyn = []
    for r in dy.iter_rows(min_row=4, values_only=True):
        if not isinstance(r[0], dt.datetime) or r[2] is None:
            continue
        dyn.append({'d': r[0].date().isoformat(), 'pl': num(r[1]), 'q': num(r[2]), 'n': num(r[3]), 'w': num(r[4]), 'nd': num(r[5]), 'c': int(r[6] or 0), 'note': txt(r[7])})
    if not dyn:
        raise SystemExit('нет строк динамики')
    asof = dyn[-1]['d']
    # --- свод
    wells = []
    for r in sv.iter_rows(min_row=4, values_only=True):
        if r[2] is None or not str(r[2]).strip().isdigit() or not r[3] or str(r[0]).strip().lower().startswith('итог'):
            continue
        wid = str(r[2]).strip()
        w = {'id': wid, 'g': txt(r[1]), 'p': txt(r[3]), 'h': txt(r[4]), 'rt': txt(r[5]), 'q': num(r[6]), 'n': num(r[7]), 'w': num(r[8]), 'sand': num(r[9]), 'tu': num(r[10]),
             'pb': num(r[11]), 'pz': num(r[12]), 'pump': txt(r[13]), 'rpm': num(r[14]), 'nd': num(r[15]) if not isinstance(r[15], str) else txt(r[15]), 'ab': num(r[16]), 'st': txt(r[17]),
             'pl': num(r[18]), 'cq': num(r[19]), 'cn': num(r[20]), 'perf': txt(r[22]), 'eff': txt(r[23]), 'pk': txt(r[24]), 'gis': txt(r[25]), 'dp': txt(r[26]), 'gf': txt(r[27]), 'pv': txt(r[28])}
        w['ev'] = events(r[21], int(asof[:4]))
        wells.append(w)
    # --- история по скважинам
    hist = {}
    start = (dt.date.fromisoformat(asof) - dt.timedelta(days=400)).isoformat()
    for w in wells:
        if w['id'] not in wb.sheetnames:
            continue
        ws = wb[w['id']]
        rows = []
        for r in ws.iter_rows(min_row=5, values_only=True):
            if not isinstance(r[0], dt.datetime):
                continue
            d = r[0].date().isoformat()
            if d > asof or d < start:
                continue
            q = num(r[1]); note = txt(r[14])
            if q is None and not note:
                continue
            rows.append([d, q, num(r[2]), num(r[3]), num(r[5]), num(r[6]), num(r[7]), num(r[8]), num(r[9]), num(r[10]), num(r[12]), txt(r[13]), note])
        hist[w['id']] = rows
    out = {'asof': asof, 'cols': ['d', 'q', 'n', 'w', 'tu', 'pb', 'pz', 'nd', 'ab', 'zb', 'rpm', 'st', 'note'], 'dyn': dyn, 'wells': wells, 'hist': hist}
    with open(dst, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('прибрежка: %d скв., %d дней динамики, на %s' % (len(wells), len(dyn), asof))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
