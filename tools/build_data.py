#!/usr/bin/env python3
"""Сборка data.json для приложения «Основные сводки».

Запуск:
    python3 tools/build_data.py <8-сводка.xlsx> <9-сводка.xlsx> <план-год.xlsx> [out=data.json]

8-сводка  — «Ежесуточные показатели» (лист '1-Мәліметтер' и далее)
9-сводка  — суточный рапорт на дату (Добыча, КРС, бурение, ...)
план-год  — помесячный план добычи/сдачи (лист 'Добыча Сдача ')
"""
import datetime, calendar
import sys, os, json, re, datetime as dt
import openpyxl

MONTHS_KK = ['қаңтар', 'ақпан', 'наурыз', 'сәуір', 'мамыр', 'маусым', 'шілде', 'тамыз', 'қыркүйек', 'қазан', 'қараша', 'желтоқсан']
MONTHS_RU = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

# ---- плановые данные (месячные планы пара/воды/ОЗПВ) лежат в data/plan.json ----

# ---- словарь казахских причин (КРС) ----
KK_REASON = {
    'сорап ақауы': 'дефект насоса', 'тұтылған': 'заклинивание/прихват', 'скқ ақауы': 'дефект НКТ',
    'саға ақауы': 'дефект устья', 'шыбық сынған': 'обрыв штанг',
}


PLAN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'plan.json')


def load_plan(f3):
    """План: data/plan.json (год, нефть, сдача, пар, Волжская вода, ОЗПВ). Если дан файл плана - обновляет нефть/сдачу."""
    P = json.load(open(PLAN_FILE, encoding='utf-8'))
    if f3 and f3 != '-' and os.path.exists(f3):
        wb3 = openpyxl.load_workbook(f3, data_only=True)
        p = wb3['Добыча Сдача ']
        P['oil'] = [p.cell(8 + m, 3).value for m in range(1, 13)]
        P['sd'] = [p.cell(8 + m, 5).value for m in range(1, 13)]
        json.dump(P, open(PLAN_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return P


def clean(v):
    if isinstance(v, str):
        if v.startswith('#'):
            return None
        return v
    if isinstance(v, float):
        return round(v, 2)
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime('%Y-%m-%d')
    if isinstance(v, dt.time):
        return v.strftime('%H:%M')
    return v


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def lab(*vals):
    s = ' | '.join(str(v).strip().replace('\n', ' ') for v in vals if v not in (None, ''))
    # убираем китайские иероглифы
    s = re.sub(r'[一-鿿（）、，：；·]+', '', s)
    return re.sub(r'\s+', ' ', s).strip(' |')


KK_RU = [('Күрделі жөндеуде', 'в капитальном ремонте'), ('күрделі жөндеуде', 'в капитальном ремонте'), ('Күрделі жөндеу', 'капитальный ремонт'),
         ('Ағымдағы жөндеуде', 'в текущем ремонте'), ('жөндеуде', 'в ремонте'), ('жөндеу', 'ремонт'), ('Бу шығыны', 'недодано пара'), ('бу шығыны', 'недодано пара'),
         ('тоқтатылды', 'остановлен'), ('тоқтады', 'остановлен'), ('қосылды', 'включён'), ('сөндірілді', 'отключён'), ('жоқ', 'нет'), ('су', 'вода'),
         ('газ', 'газ'), ('тн', ' т')]


KK_RU2 = [('токтады', 'остановлен'), ('электроқозғалтқышы', 'эл.двигатель'), ('қозғалтқышы', 'двигатель'), ('шықты', 'вышел'), ('Aпатты', 'аварийно'), ('т/сағаттан', 'т/ч'), ('т/сағатқа', 'т/ч'), ('тн/сағ', 'т/ч'), ('т/сағ', 'т/ч'), ('сағаттан', 'ч'), ('сағатқа', 'ч'), ('Сағ-', 'в '), ('тоқ', 'ток'), ('нашарлауына', 'ухудшения'), ('оттың жануы', 'горения'), ('су ', 'воды '), ('апатты', 'аварийно'), ('аппатты', 'аварийно'), ('тоқтатылды', 'остановлен'), ('тоқтады', 'остановлен'), ('тоқтап', 'остановлен'), ('жұмысқа қосылды', 'включён в работу'),
          ('жұыска косылды', 'включён в работу'), ('іске қосылды', 'включён'), ('қосылды', 'включён'), ('косылды', 'включён'), ('жабылды', 'закрыта'), ('ашылды', 'открыта'),
          ('ұңғылары', 'скв.'), ('ұңғысы', 'скв.'), ('ұнғысы', 'скв.'), ('ұнғылары', 'скв.'), ('ұңғылар', 'скв.'), ('ұңғы', 'скв.'), ('Сағат', 'в'), ('сағат', 'в'), ('Сағ ', 'в '),
          ('байланысты', 'в связи с'), ('баиланысты', 'в связи с'), ('байланыс', 'в связи с'), ('Су шығыны', 'Расход воды'), ('Бу шығыны', 'Расход пара'), ('шығыны', 'расход'),
          ('Ток көзінің шектеуіне', 'ограничения электропитания'), ('Ток көзінен', 'от источника питания'), ('Тоқ көзінен', 'от источника питания'), ('БҚ тоқ сөнуінен', 'из-за пропадания тока'),
          ('Токтан Посадка', 'посадка тока (сбой электроснабжения)'), ('түсірілді', 'снижен'), ('көтерілді', 'повышен'), ('көтердік', 'повысили'), ('көтермей тұр', 'не набирает'),
          ('тесілуіне', 'прорыва'), ('тесілді', 'прорыв'), ('тесіліп', 'прорыв'), ('тесік', 'отверстие'), ('құбырының', 'трубы'), ('құбырында', 'в трубе'), ('құбыры', 'труба'), ('құбыр', 'труба'),
          ('Топка ішінен', 'Внутри топки'), ('сорабының', 'насоса'), ('сорабында', 'насоса'), ('сорабы', 'насос'), ('қысымы', 'давление'), ('қысым', 'давление'), ('ауыстыру', 'замена'),
          ('жоспарлы', 'плановая'), ('жөндеу', 'ремонт'), ('пайда болып', 'появился'), ('кейін', 'после'), ('және', 'и'), ('Бу', 'Пар'), (' бу ', ' пар '), ('сеператорынан', 'сепаратора'),
          ('деаэраторына', 'деаэратора'), ('жетіспеуіне', 'нехватки'), ('жетіспеу', 'нехватка'), ('шектеуінен', 'ограничения'), ('шектеуіне', 'ограничения'), ('әсерінен', 'из-за влияния'),
          ('кабелі күйген', 'кабель сгорел'), ('қазаны', 'котла'), ('двигателі', 'двигатель'), ('ақауы', 'неисправность'), ('ақауынан', 'от неисправности'), ('істен', 'из строя'),
          ('кесте бойынша', 'по графику'), ('куәландыру', 'освидетельствование'), ('ағат', 'ч')]


def ru_note(t):
    t = re.sub(r'^[А-ЯӘІҢҒҮҰҚӨҺ][а-яәіңғүұқөһ]+ [А-ЯӘІҢҒҮҰҚӨҺ][а-яәіңғүұқөһ]+ [А-ЯӘІҢҒҮҰҚӨҺ][а-яәіңғүұқөһ]+:\s*', '', str(t).strip())
    t = re.sub(r'\s+', ' ', t)
    return t.strip()


def ru_text(s):
    for a, b in KK_RU:
        s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()


def unit_reasons(text):
    """Причины по установкам из текста пояснения: 'СПГУ-18тн №2 Күрделі жөндеуде. Бу шығыны: 384тн' -> {('СПГУ',2): 'в капитальном ремонте. недодано пара: 384 т'}"""
    out = {}
    pat = re.compile(r'(СПГУ|МПГУ)[-\w. ]*?№\s*(\d+)', re.I)
    ms = list(pat.finditer(text))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out[(m.group(1).upper(), int(m.group(2)))] = ru_text(text[m.end():end]).strip(' .,;:')
    return out


MKK = {n.lower(): i + 1 for i, n in enumerate(MONTHS_KK)}


def parse_liq(ws, month, day):
    """лист 'Qж.': итого / ЦДН-1..3 / ГЗУ; Кориолис, без регенерации, замер, обводнённость; по месяцам года"""
    res = {}
    sec = None
    for r in range(1, ws.max_row + 1):
        a = ws.cell(r, 1).value
        mon = ws.cell(r, 2).value
        if isinstance(a, str) and a.strip():
            t = a.strip()
            if re.match(r'Барлығы:\s*МӨЦ-1\s*\+', t):
                sec = 'ИТОГО'
            elif re.match(r'Барлығы:\s*МӨЦ-([123])', t):
                sec = 'ЦДН-' + re.match(r'Барлығы:\s*МӨЦ-([123])', t).group(1)
            elif t.startswith('ГЗУ'):
                sec = re.sub(r'\s+', ' ', t)
            else:
                sec = None
        if not isinstance(mon, str) or mon.strip().lower() not in MKK or sec is None:
            continue
        m = MKK[mon.strip().lower()]
        if m > month:
            continue
        kind_t = str(ws.cell(r, 3).value or '')
        if 'экол' in kind_t:
            continue
        if '% Суы' in kind_t:
            kind = 'wc'
        elif 'регенерациясыз' in kind_t:
            kind = 'noreg'
        elif 'Замеру' in kind_t:
            kind = 'zam'
        elif 'Кариол' in kind_t:
            kind = 'kor'
        else:
            continue
        n = day if m == month else 31
        vals = []
        for c in range(4, 4 + n):
            v = ws.cell(r, c).value
            vals.append(round(v, 1) if isinstance(v, (int, float)) and not isinstance(v, bool) and v else None)
        while vals and vals[-1] is None:
            vals.pop()
        res.setdefault(str(m), {}).setdefault(sec, {})[kind] = vals
    return res


def row_vals(ws, r, c0, n=31):
    out = []
    for c in range(c0, c0 + n):
        v = ws.cell(r, c).value
        out.append(round(v, 2) if isinstance(v, (int, float)) and not isinstance(v, bool) else None)
    return out


def trim(arr):
    while arr and arr[-1] is None:
        arr = arr[:-1]
    return arr


def find_month_rows(ws, col, names):
    res = {}
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, col).value
        if isinstance(v, str):
            k = v.strip().lower()
            for i, n in enumerate(names):
                if k == n.lower() or k == 'параметры ' + n.lower():
                    res.setdefault(i + 1, r)
    return res


# ---------- посуточные данные по каждой установке (листы СПГУ, МПГУ, ППГ файла 8) ----------
def _pkey(l):
    l = re.sub(r'\s+', '', str(l or '')).lower()
    if l.startswith('выработка'): return 's'
    if l.startswith('сухость'): return 'd'
    if l[:3] in ('tпа', 'тпа'): return 't'
    if l[:4] in ('ргаз', 'pгаз'): return 'pg'
    if l[:4] in ('ркол', 'pкол'): return 'pk'
    if l.startswith(('pкотл', 'ркотл')): return 'pb'
    if l.startswith('отраб'): return 'h'
    if l.startswith('сбросн'): return 'w'
    return None


def parse_units(wb8, month, day, year):
    """-> список установок: {id, kind, no, where, m:{месяц:{s,d,h,(t,pg,pk,w)}}}. Будущие дни текущего месяца отрезаны."""
    import calendar
    out = {}
    specs = [('СПГУ', 'СПГУ-18тн', lambda a: 'СПГУ' in a), ('МПГУ', 'МПГУ-11тн', lambda a: 'МПГУ' in a),
             ('ППГ', 'МПГУ-23т', lambda a: 'МПГУ' in a and '23' in a)]
    for sh, kind, ok in specs:
        if sh not in wb8.sheetnames:
            continue
        ws = wb8[sh]
        label = None
        ctx = None
        for rowc in ws.iter_rows(min_row=1, max_col=36):
            r = tuple(c.value for c in rowc)
            a = r[0]
            if isinstance(a, str) and a.strip():
                label = re.sub(r'\s+', ' ', a.strip())
            pk = _pkey(r[2])
            mo = r[3]
            if pk is None or not isinstance(mo, (int, float)) or not 1 <= int(mo) <= 12:
                continue
            mo = int(mo)
            if pk == 's':
                if not label or not ok(label) or mo > month:
                    ctx = None
                    continue
                mm = re.search(r'№\s*(\d+)', label)
                if not mm:
                    ctx = None
                    continue
                no = int(mm.group(1))
                uid = '%s №%d' % (kind, no)
                u = out.setdefault(uid, {'id': uid, 'kind': kind, 'no': no, 'where': None, 'm': {}})
                wh = re.search(r'ППГ-?\s*(\d)', label)
                if wh and mo == month:
                    u['where'] = 'ППГ-' + wh.group(1)
                ctx = (u, mo)
            elif ctx is None or ctx[1] != mo:
                continue
            u, mo = ctx
            nd = calendar.monthrange(year, mo)[1]
            n = day if mo == month else nd
            if mo >= month - 6:
                for c in rowc[4:4 + n]:
                    if c.comment and c.comment.text.strip():
                        k = '%04d-%02d-%02d' % (year, mo, c.column - 4)
                        tx = ru_note(c.comment.text)
                        nt = u.setdefault('notes', {})
                        if tx and tx not in nt.get(k, []):
                            nt.setdefault(k, []).append(tx)
            vals = []
            for v in r[4:4 + n]:
                vals.append(round(float(v), 1) if isinstance(v, (int, float)) and not isinstance(v, bool) else None)
            u['m'].setdefault(str(mo), {})[pk] = vals
    res = sorted(out.values(), key=lambda x: (x['kind'], x['no']))
    keep_full = {'s', 'd', 'h'}
    for u in res:
        for mo, blk in list(u['m'].items()):
            for k in list(blk):
                if k not in keep_full and int(mo) < month - 1:
                    del blk[k]
    return res


def unit_status(u, month, day):
    """состояние на последний день, серия «с какого дня», недодано пара. Типовая выработка = медиана рабочих дней за 30 суток."""
    import statistics
    seq = []   # (месяц, день, s, h, d) в хронологии
    for mo in sorted(u['m'], key=int):
        b = u['m'][mo]
        for i, sv in enumerate(b.get('s', [])):
            seq.append((int(mo), i + 1, sv, (b.get('h') or [None] * 40)[i] if i < len(b.get('h') or []) else None,
                        (b.get('d') or [None] * 40)[i] if i < len(b.get('d') or []) else None))
    if not seq:
        return None
    last = seq[-1]
    run30 = [x[2] for x in seq[-31:-1] if x[2] and x[2] > 0]
    ref = statistics.median(run30) if run30 else (last[2] or 0)
    # типовая не должна быть занижена длинным простоем: берём 85-й перцентиль рабочих дней за 90 суток
    run90 = sorted(x[2] for x in seq[-91:] if x[2] and x[2] > 0)
    if run90:
        p85 = run90[min(len(run90) - 1, int(len(run90) * 0.85))]
        ref = max(ref, p85 * 0.97)
    s = last[2] or 0
    stopped = s <= 0 or (last[3] is not None and last[3] <= 0 and s <= 0)
    st = 'stop' if stopped else ('low' if ref and s < ref * 0.95 else 'ok')
    # серия
    streak = 0
    for x in reversed(seq):
        v = x[2] or 0
        cond = (v <= 0) if st == 'stop' else (v < ref * 0.95 and v > 0)
        if st == 'ok' or not cond:
            break
        streak += 1
    since = None
    if streak:
        x = seq[-streak]
        since = '%04d-%02d-%02d' % (u.get('_year', 2026), x[0], x[1])
    # последний рабочий день (для stop)
    lastrun = None
    for x in reversed(seq):
        if (x[2] or 0) > 0:
            lastrun = x
            break
    # недодано пара за текущий месяц
    cur = u['m'].get(str(month), {}).get('s', [])
    lost_m = sum(max(0, ref - (v or 0)) for v in cur) if ref else 0
    zero_days_m = sum(1 for v in cur if not v)
    low_days_m = sum(1 for v in cur if v and ref and v < ref * 0.95)
    dry_last = last[4]
    dry30 = [x[4] for x in seq[-14:] if x[4]]
    return {'status': st, 'steam': s, 'ref': round(ref), 'hours': last[3], 'dry': dry_last, 'dry14': round(sum(dry30) / len(dry30), 1) if dry30 else None,
            'streak': streak, 'since': since, 'lastRun': (lastrun[2] if lastrun else None),
            'loss': round(max(0, ref - s)), 'lostMonth': round(lost_m), 'zeroDaysMonth': zero_days_m, 'lowDaysMonth': low_days_m}


# ---------- газ (лист «Прием и расход газа»), погода, годовые показатели ----------
MON_RU = ['январ', 'феврал', 'март', 'апрел', 'май', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр']


def _gkey(sec, c, last):
    c = re.sub(r'\s+', ' ', str(c or '')).strip().lower()
    if not c:
        return None
    if sec == 'in':
        for k, p in (('total', 'всего 合计'), ('kal', 'каламкас'), ('a1', 'агрс-1'), ('a3', 'агрс-3'), ('a4', 'агрс-4'), ('pout', 'р газа на выходе'),
                     ('assoc', 'попутный газ от гку'), ('loss_a', 'технологические потери попутного'), ('loss_n', 'технологические потери природный'), ('loss_t', 'всего: технолог')):
            if c.startswith(p):
                return 'in_' + k
        if c.startswith('р ') and last:
            return last + '_p'
        if c.startswith('t ') and last:
            return last + '_t'
    else:
        for k, p in (('total', 'всего 合计'), ('ppg', 'ппг'), ('mpgu', 'мпгу'), ('spgu', 'спгу'), ('cppn', 'цппн cpc всего'), ('cppn_agrs', 'цппн cpc агрс'),
                     ('cppn_assoc', 'цппн cpc попутный'), ('dns2', 'днс-2'), ('cdn3', 'цдн-3'), ('ctvs', 'цтвс'), ('cdn1', 'цдн-1'),
                     ('kot_base', 'котельная базы'), ('kot3', 'котельная №3'), ('kot4', 'котельная № 4')):
            if c.startswith(p):
                return 'out_' + k
    return None


def parse_sheet_notes(wb8, month, day, year):
    """Примечания (комментарии к ячейкам) листов ОЗПВ, Волжская вода, Прием и расход газа -> {ключ: {дата: [тексты]}}."""
    import calendar
    out = {'ozpv': {}, 'volga': {}, 'gas': {}}
    def put(key, mo, dd, tx, lab=None):
        if not tx or mo > month or dd < 1 or dd > calendar.monthrange(year, mo)[1] or (mo == month and dd > day):
            return
        k = '%04d-%02d-%02d' % (year, mo, dd)
        v = tx if lab is None else lab + ': ' + tx
        L = out[key].setdefault(k, [])
        if v not in L:
            L.append(v)
    if 'ОЗПВ' in wb8.sheetnames:
        ws = wb8['ОЗПВ']
        rows = find_month_rows(ws, 1, MONTHS_KK)
        ms = sorted(rows.items(), key=lambda x: x[1])
        for r in ws.iter_rows():
            for c in r:
                if c.comment and c.column >= 2 and c.comment.text.strip():
                    mo = None
                    for m, rr in ms:
                        if rr <= c.row:
                            mo = m
                    if mo:
                        put('ozpv', mo, c.column - 1, ru_note(c.comment.text))
    if 'Волжская вода' in wb8.sheetnames:
        ws = wb8['Волжская вода']
        for r in ws.iter_rows():
            for c in r:
                if c.comment and c.column >= 5 and c.comment.text.strip():
                    mo = (c.row - 3) // 36 + 1
                    if 1 <= mo <= 12:
                        put('volga', mo, c.column - 4, ru_note(c.comment.text))
    if 'Прием и расход газа' in wb8.sheetnames:
        ws = wb8['Прием и расход газа']
        cur = None
        for r in ws.iter_rows(max_col=40):
            a = str(r[0].value or '')
            if 'Параметры' in a:
                cur = next((i + 1 for i, m in enumerate(MON_RU) if m in a.lower()), None)
                continue
            if cur is None:
                continue
            lab = re.sub(r'\s+', ' ', str(r[2].value or '')).strip()[:40]
            for c in r:
                if c.comment and c.column >= 4 and c.comment.text.strip():
                    put('gas', cur, c.column - 3, ru_note(c.comment.text), lab or None)
    return out


def parse_gas(wb8, month, day, year):
    if 'Прием и расход газа' not in wb8.sheetnames:
        return {}
    import calendar
    ws = wb8['Прием и расход газа']
    out = {}
    cur = None
    sec = None
    last = None
    for r in ws.iter_rows(min_row=1, max_col=36, values_only=True):
        a = str(r[0] or '')
        if 'Параметры' in a:
            al = a.lower()
            cur = next((i + 1 for i, m in enumerate(MON_RU) if m in al), None)
            sec = None
            continue
        if cur is None or cur > month:
            continue
        if a.startswith('Прием'):
            sec = 'in'
        elif a.startswith('Расход'):
            sec = 'out'
        if sec is None:
            continue
        k = _gkey(sec, r[2], last)
        if not k:
            continue
        if k in ('in_a1', 'in_a3', 'in_a4'):
            last = k
        n = day if cur == month else calendar.monthrange(year, cur)[1]
        vals = [round(float(v), 2) if isinstance(v, (int, float)) and not isinstance(v, bool) else None for v in r[3:3 + n]]
        out.setdefault(str(cur), {})[k] = vals
    return out


def parse_wx(wb8, month, day, year):
    """Температура воздуха (среднесуточная) и скорость ветра по дням"""
    if 'Т и скорость ветра' not in wb8.sheetnames:
        return {}
    ws = wb8['Т и скорость ветра']
    res = {}
    cur = None
    for r in ws.iter_rows(min_row=1, max_col=16, values_only=True):
        a = r[0]
        if a is not None and str(a).strip():
            try:
                cur = a.date() if hasattr(a, 'date') else datetime.date.fromisoformat(str(a).strip()[:10])
            except Exception:
                cur = None
        if cur is None:
            continue
        lab = str(r[1] or '').lower()
        v = r[14]
        if not isinstance(v, (int, float)):
            continue
        if lab.startswith('t-') or lab.startswith('т-'):
            res.setdefault(cur.isoformat(), {})['t'] = round(float(v), 1)
        elif lab.startswith('жел жыл'):
            res.setdefault(cur.isoformat(), {})['w'] = round(float(v), 1)
    keys = sorted(res)
    keys = [k for k in keys if k <= '%04d-%02d-%02d' % (year, month, day)][-120:]
    return {k: res[k] for k in keys}


def parse_ind(wb8):
    """Лист «Показатели»: месяц/год/годовой план/отклонение по основным показателям"""
    if 'Показатели ' not in wb8.sheetnames:
        return []
    ws = wb8['Показатели ']
    out = []
    for r in ws.iter_rows(min_row=4, max_row=60, max_col=17, values_only=True):
        lab = r[1]
        if not lab or not isinstance(r[2], (int, float)) and not isinstance(r[14], (int, float)):
            continue
        name = re.split(r'[\u4e00-\u9fff]', re.sub(r'\s+', ' ', str(lab)).strip())[0].strip()
        mv = [round(float(x), 1) if isinstance(x, (int, float)) else None for x in r[2:14]]
        yr = r[14] if isinstance(r[14], (int, float)) else None
        pl = r[15] if isinstance(r[15], (int, float)) else None
        out.append({'n': name, 'm': mv, 'y': yr, 'p': pl})
    return out


# ---------- простои добывающих по ЦДН/ГЗУ (лист «Сут.рапортАО КБМ») ----------
GZU_CDN = {'12 ВВГ': 'ЦДН-1', '12А ВВГ': 'ЦДН-1', '33 ПТВ': 'ЦДН-1', '34 ПТВ': 'ЦДН-1', '16 ПТВ': 'ЦДН-2', '27 ПТВ': 'ЦДН-2',
           '30 ПТВ': 'ЦДН-3', '30А ПТВ': 'ЦДН-3', '31 ПТВ': 'ЦДН-3', '32 ПТВ': 'ЦДН-3'}


def _gname(a):
    a = re.sub(r'\s+', ' ', str(a or '')).strip().upper().replace('V V G', 'VVG').replace('VVG', 'ВВГ').replace('PTV', 'ПТВ').replace('A ', 'А ')
    a = a.replace('12А', '12А').replace('30A', '30А').replace('12A', '12А')
    return a


def parse_idle_gzu(wb8):
    nm = 'Сут.рапортАО КБМ'
    if nm not in wb8.sheetnames:
        return {}
    ws = wb8[nm]
    R = [tuple(r) for r in ws.iter_rows(min_row=1, max_row=520, max_col=52, values_only=True)]
    num_ = lambda v: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
    fund = {}
    for i in range(4, 17):
        r = R[i]
        g = _gname(r[0])
        if g in GZU_CDN or g.startswith('ВСЕГО ПО ЦДН') or g.startswith('АО'):
            key = g if g in GZU_CDN else (g.replace('ВСЕГО ПО ', '') if g.startswith('ВСЕГО') else 'КБМ')
            fund[key] = {'exp': num_(r[7]), 'idle_ns': num_(r[15]), 'work': num_(r[28]), 'stop': num_(r[39]), 'df': num_(r[42]),
                         'loss_q': 0}
    ev = {}
    for i in range(20, 31):
        r = R[i]
        g = _gname(r[8])
        if g in GZU_CDN or g.replace(' П', ' ПТВ') in GZU_CDN:
            g = g if g in GZU_CDN else g.replace(' П', ' ПТВ')
            on = str(r[0] or '').strip(); off = str(r[4] or '').strip()
            ev[g] = {'on': '' if on in ('0', '0.0') else on, 'off': '' if off in ('0', '0.0') else off}
    # блоки по ГЗУ
    starts = []
    for i in range(62, len(R)):
        a = R[i][0]
        if a and re.match(r'^\s*\d+\s*[а-яa-z]?\s*(ввг|птв)', str(a), re.I):
            starts.append((i, _gname(a)))
    wells = []
    CAT = [(1, 'ПРС', None), (5, 'ОПРС', 9), (13, 'Затоварка ЦПС', None), (17, 'Нет э/э, оборудования', None), (21, 'Регулирование отбора', 25),
           (26, 'Исследование', 30), (31, 'Влияние бурения', 35)]
    for bi, (st, g) in enumerate(starts):
        end = starts[bi + 1][0] if bi + 1 < len(starts) else min(len(R), st + 60)
        krs = okrs = False
        for i in range(st, end):
            r = R[i]
            if str(r[1] or '').strip() == 'КРС':
                krs = True
            if str(r[5] or '').strip() == 'ОКРС':
                okrs = True
            for c0, cat, rc in CAT:
                w = r[c0 + 1]
                if not isinstance(w, str) or w.strip() in ('', '0'):
                    continue
                c = cat
                if cat == 'ПРС' and krs:
                    c = 'КРС'
                if cat == 'ОПРС' and okrs:
                    c = 'ОКРС'
                why = str(r[rc] or '').strip() if rc else ''
                if why in ('0', '0.0'):
                    why = ''
                wells.append({'g': g, 'cdn': GZU_CDN.get(g, ''), 'cat': c, 'w': w.strip(), 'ql': round(num_(r[c0 + 2]), 1), 'qo': round(num_(r[c0 + 3]), 1),
                              'why': ru_text(why)})
    causes = {}
    hdr = R[45]
    cols = [(j, _gname(v)) for j, v in enumerate(hdr) if isinstance(v, str) and _gname(v) in GZU_CDN]
    labs = []
    for i in range(48, 61):
        lab = re.sub(r'\s+', ' ', re.split(r'[\u4e00-\u9fff]', str(R[i][0] or ''))[0]).strip(' /')
        labs.append((i, lab))
    for j, g in cols:
        d = {}
        for i, lab in labs:
            r = R[i]
            n = num_(r[j + 2])
            if n or num_(r[j + 3]):
                d[lab] = {'n': int(n), 'ql': round(num_(r[j + 3]), 1), 'qo': round(num_(r[j + 4]), 1)}
        causes[g] = d
    return {'fund': fund, 'ev': ev, 'wells': wells, 'causes': causes}


def main():
    # usage: build_data.py <8.xlsx> <9.xlsx> [<план-год.xlsx>|-] [out=data.json]
    f8, f9 = sys.argv[1:3]
    f3 = sys.argv[3] if len(sys.argv) > 3 else '-'
    out = sys.argv[4] if len(sys.argv) > 4 else 'data.json'
    wb8 = openpyxl.load_workbook(f8, data_only=True)
    wb9 = openpyxl.load_workbook(f9, data_only=True)
    PLAN = load_plan(f3)
    STEAM_PLAN_MONTH = PLAN['steam']; VOLGA_PLAN_MONTH = PLAN['volga']

    # ---------- дата ----------
    s1 = wb8['1-Мәліметтер']
    d = s1['AL1'].value
    day = int(s1['AM1'].value)
    month = d.month
    dim = (dt.date(d.year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day
    D = {'meta': {'date': d.strftime('%Y-%m-%d'), 'day': day, 'month': month, 'year': d.year, 'dim': dim,
                  'months': MONTHS_RU}}

    # ---------- план по месяцам (файл 3) ----------
    oil_plan = PLAN['oil']; sd_plan = PLAN['sd']; gas_plan = PLAN.get('gas')
    if PLAN.get('year') and PLAN['year'] != d.year:
        print('ВНИМАНИЕ: план в data/plan.json на %s год, а сводка за %s — обновите план' % (PLAN['year'], d.year))

    # ---------- основные ряды из листа 1-Мәліметтер ----------
    def series_first(row0, plan_month, name, unit, with_plan_cols=True):
        s = {'name': name, 'unit': unit, 'daily': {}, 'dayPlan': {}, 'monthPlan': {}}
        for m in range(1, 13):
            r = row0 + m - 1
            vals = row_vals(s1, r, 4, 31)
            vals = trim(vals)
            if m <= month:
                s['daily'][m] = vals
            if with_plan_cols:
                s['dayPlan'][m] = num(s1.cell(r, 35).value)
            s['monthPlan'][m] = plan_month[m - 1] if plan_month else None
        return s

    series = {}
    series['oil'] = series_first(17, oil_plan, 'Добыча нефти', 'т')
    series['sd'] = series_first(41, sd_plan, 'Сдача нефти', 'т')
    # пар
    steam = {'name': 'Закачка пара', 'unit': 'т', 'daily': {}, 'dayPlan': {}, 'monthPlan': {}}
    for m in range(1, 13):
        if m <= month:
            steam['daily'][m] = trim(row_vals(s1, 160 + m, 4, 31))
        dm = (dt.date(d.year + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
        steam['monthPlan'][m] = STEAM_PLAN_MONTH[m - 1]
        steam['dayPlan'][m] = round(STEAM_PLAN_MONTH[m - 1] / dm, 2)
    series['steam'] = steam
    # ОЗПВ (прием опресненной воды) – лист ОЗПВ
    sw = wb8['ОЗПВ']
    oz_rows = find_month_rows(sw, 1, MONTHS_KK)
    ozpv = {'name': 'Опреснённая вода ОЗПВ', 'unit': 'м³', 'daily': {}, 'dayPlan': {}, 'monthPlan': {}}
    for m in range(1, month + 1):
        ozpv['daily'][m] = trim(row_vals(sw, oz_rows[m] + 1, 2, 31))
    for mm, pv in PLAN['ozpv_month'].items():
        ozpv['monthPlan'][int(mm)] = pv
    for mm_, pv_ in ozpv['monthPlan'].items():
        ozpv['dayPlan'][mm_] = round(pv_ / calendar.monthrange(d.year, mm_)[1], 2)
    series['ozpv'] = ozpv
    # Волжская вода – лист Волжская вода
    sv = wb8['Волжская вода']
    vv_rows = find_month_rows(sv, 1, MONTHS_RU + [])
    volga = {'name': 'Волжская вода', 'unit': 'м³', 'daily': {}, 'dayPlan': {}, 'monthPlan': {}}
    for m in range(1, month + 1):
        st = 3 + 36 * (m - 1)
        assert 'Прием Волжской' in str(sv.cell(st + 3, 1).value), (m, sv.cell(st + 3, 1).value)
        volga['daily'][m] = trim(row_vals(sv, st + 3, 5, 31))
    for m in range(1, 13):
        dm = (dt.date(d.year + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
        volga['monthPlan'][m] = VOLGA_PLAN_MONTH[m - 1]
        volga['dayPlan'][m] = round(VOLGA_PLAN_MONTH[m - 1] / dm, 2)
    series['volga'] = volga
    # Сдача на битум
    bit = {'name': 'Сдача нефти на битум', 'unit': 'т', 'monthFact': {}, 'monthPlan': {}}
    for m in range(1, month + 1):
        pr = 185 + 2 * (m - 1)
        bit['monthPlan'][m] = num(s1.cell(pr, 37).value)
        bit['monthFact'][m] = num(s1.cell(pr + 1, 37).value)
    series['bitum'] = bit
    # закачка воды в пласт (внутриконтурная по Siemens) - план из 9 файла
    D['series'] = series

    # ---------- сводные цифры (как в еженедельном отчёте ПУ) ----------
    def summ(key):
        s = series[key]
        dm = dim
        mf = sum(x or 0 for x in s['daily'][month][:day])
        mp = (s['dayPlan'][month] or 0) * day
        ytd_f = sum(sum(x or 0 for x in s['daily'][m][:(day if m == month else 31)]) for m in range(1, month + 1))
        ytd_p = sum((s['monthPlan'].get(m) or 0) for m in range(1, month)) + mp
        yp = sum((s['monthPlan'].get(m) or 0) for m in range(1, 13))
        return {'monthPlan': s['monthPlan'][month], 'mtdPlan': round(mp), 'mtdFact': round(mf), 'mtdDev': round(mf - mp),
                'yearPlan': round(yp), 'ytdPlan': round(ytd_p), 'ytdFact': round(ytd_f), 'ytdDev': round(ytd_f - ytd_p),
                'dayPlan': s['dayPlan'][month], 'dayFact': s['daily'][month][day - 1]}

    summary = {k: summ(k) for k in ('oil', 'sd', 'steam', 'volga')}
    oz = summ('ozpv')
    oz_pm = {int(k): v for k, v in PLAN['ozpv_month'].items()}
    oz_known = PLAN['ozpv_before'] + sum(v for m_, v in oz_pm.items() if m_ < month)   # янв-окт одной суммой + полные месяцы
    oz['yearPlan'] = PLAN['ozpv_before'] + sum(oz_pm.values())
    oz['ytdPlan'] = round(oz_known + oz['mtdPlan']) if month >= min(oz_pm) else None
    oz['ytdDev'] = oz['ytdFact'] - oz['ytdPlan'] if oz['ytdPlan'] is not None else None
    summary['ozpv'] = oz
    bf = sum(bit['monthFact'].values() or [0])
    summary['bitum'] = {'monthPlan': None, 'mtdPlan': bit['monthPlan'].get(month) or 0, 'mtdFact': bit['monthFact'].get(month),
                        'mtdDev': bit['monthFact'].get(month), 'yearPlan': None, 'ytdPlan': None, 'ytdFact': bf, 'ytdDev': bf}
    D['summary'] = summary

    # ---------- фонды ----------
    sf = wb8['Доб.фонд']
    rows = find_month_rows(sf, 1, MONTHS_KK)
    fund_p = {}
    offs = {'exploit': 2, 'active': 5, 'bd': 8, 'develop': 9, 'working': 10, 'idle': 14, 'idleLiquid': 15, 'idleOil': 16,
            'idleTx': 17, 'idleTxLiq': 20, 'idleTxOil': 21, 'idleTg': 22, 'idleTgLiq': 25, 'idleTgOil': 26}   # тех. (522,525,526) и технолог. (527,530,531) простой
    for m in range(1, month + 1):
        st = rows[m]
        fund_p[m] = {k: trim(row_vals(sf, st + o, 4, 31)) for k, o in offs.items()}
        fund_p[m]['_labels'] = {k: lab(sf.cell(st + o, 1).value, sf.cell(st + o, 2).value, sf.cell(st + o, 3).value) for k, o in offs.items()} if m == month else None
    D['fundProd'] = fund_p
    sfi = wb8['Нагнет.фонд']
    rowsi = find_month_rows(sfi, 1, MONTHS_KK)
    fund_i = {}
    inj_blocks = {}
    for m in range(1, month + 1):
        st = rowsi[m]
        rs = []
        for r in range(st + 2, st + 40):
            l = lab(sfi.cell(r, 1).value)
            if not l and not any(sfi.cell(r, c).value is not None for c in range(3, 8)):
                break
            if str(sfi.cell(r, 1).value or '').strip() in MONTHS_KK or str(sfi.cell(r, 1).value or '').startswith('Параметры'):
                break
            rs.append({'l': l or lab(sfi.cell(r, 2).value), 'v': trim(row_vals(sfi, r, 3, 31))})
        inj_blocks[m] = rs
    D['fundInj'] = inj_blocks

    # ---------- простои добывающих ----------
    sp = wb8['Простой доб. скв.']
    idle_p = {}
    for m in range(1, month + 1):
        st = 4 + 18 * (m - 1)
        causes = []
        for r in range(st + 3, st + 17):
            l = lab(sp.cell(r, 2).value)
            if not l:
                continue
            wells = [clean(sp.cell(r, 3 + 2 * i).value) for i in range(31)]
            loss = [clean(sp.cell(r, 4 + 2 * i).value) for i in range(31)]
            causes.append({'l': l, 'w': trim([num(x) for x in wells]), 'q': trim([num(x) for x in loss])})
        idle_p[m] = causes
    D['idleProd'] = idle_p
    sn = wb8['Простой нагн. скв.']
    idle_i = {}
    for m in range(1, month + 1):
        st = 4 + 17 * (m - 1)
        causes = []
        for r in range(st + 3, st + 17):
            l = lab(sn.cell(r, 2).value)
            if not l:
                continue
            causes.append({'l': l, 'w': trim(row_vals(sn, r, 3, 31))})
        idle_i[m] = causes
    D['idleInj'] = idle_i

    # ---------- закачка воды (ППД) ----------
    sz = wb8['Закачка воды(сброс)']
    zrows = find_month_rows(sz, 1, MONTHS_KK)
    inj = {}
    for m in range(1, month + 1):
        st = zrows[m]
        rs = []
        for r in range(st + 1, st + 66):
            a = sz.cell(r, 1).value
            if isinstance(a, str) and a.startswith('Параметры'):
                break
            l = lab(a, sz.cell(r, 2).value, sz.cell(r, 3).value)
            vals = trim(row_vals(sz, r, 4, 31))
            if l or vals:
                rs.append({'l': l, 'v': vals})
        inj[m] = rs
    D['inj'] = inj

    # ---------- пар: ППГ / СПГУ / МПГУ ----------
    gens = {}
    for name in ('ППГ', 'СПГУ', 'МПГУ'):
        ws = wb8[name]
        gm = {}
        for m in range(1, month + 1):
            rs = []
            first = None
            for r in range(1, 200):
                v = ws.cell(r, 4).value
                if isinstance(v, str) and v.strip().lower() == MONTHS_KK[m - 1] and first is None and r > 4:
                    first = r
                if first is not None and r >= first:
                    if r - first > 6:
                        break
                    l = lab(ws.cell(r, 1).value, ws.cell(r, 3).value)
                    rs.append({'l': l, 'v': trim(row_vals(ws, r, 5, 31))})
            gm[m] = rs
        gens[name] = gm
    # простои скважин ППГ
    ws = wb8['ППГ']
    stops = {}
    for m in range(1, month + 1):
        r0 = 101 + 4 * (m - 1)
        rs = []
        for r in range(r0, r0 + 4):
            rs.append({'l': lab(ws.cell(r, 1).value), 'v': trim(row_vals(ws, r, 5, 31))})
        stops[m] = rs
    gens['ППГ_stop'] = stops
    D['gens'] = gens

    # ---------- водные балансы ----------
    vb = {}
    for m in range(1, month + 1):
        st = 3 + 36 * (m - 1)
        rs = []
        for r in range(st + 2, st + 34):
            l = lab(sv.cell(r, 1).value, sv.cell(r, 3).value)
            vals = trim(row_vals(sv, r, 5, 31))
            if l and vals:
                rs.append({'l': l, 'v': vals})
        vb[m] = rs
    D['volgaBal'] = vb
    oz_bal = {}
    for m in range(1, month + 1):
        st = oz_rows[m]
        rs = []
        for r in range(st + 1, st + 12):
            l = lab(sw.cell(r, 1).value)
            vals = trim(row_vals(sw, r, 2, 31))
            if l and vals:
                rs.append({'l': l, 'v': vals})
        oz_bal[m] = rs
    D['ozpvBal'] = oz_bal

    # ---------- химреагенты ----------
    sc = wb8['хим.реагент']
    crow = find_month_rows(sc, 1, MONTHS_KK)
    chem = {}
    for m in range(1, month + 1):
        st = crow[m]
        rs = []
        for r in range(st + 2, st + 21):
            l = lab(sc.cell(r, 2).value)
            vals = trim(row_vals(sc, r, 6, 31))
            if l and vals:
                rs.append({'l': l, 'v': vals})
        chem[m] = rs
    D['chem'] = chem

    # ================= 9-я сводка (суточный рапорт) =================
    r9 = wb9['Добыча']
    today = {}
    today['gas'] = {'plan': num(r9['C10'].value), 'fact': num(r9['D10'].value), 'mtdPlan': num(r9['F10'].value), 'mtdFact': num(r9['G10'].value)}
    today['water'] = {
        'podtov': {'dayPlan': num(r9['C14'].value), 'dayFact': num(r9['D14'].value), 'mtdPlan': num(r9['F14'].value), 'mtdFact': num(r9['G14'].value), 'monthPlan': num(r9['B14'].value)},
        'steam': {'dayPlan': num(r9['C15'].value), 'dayFact': num(r9['D15'].value), 'mtdPlan': num(r9['F15'].value), 'mtdFact': num(r9['G15'].value)},
    }
    today['oilDay'] = {'plan': num(r9['C5'].value), 'fact': num(r9['D5'].value), 'sdPlan': num(r9['J5'].value), 'sdFact': num(r9['K5'].value)}
    today['fundProd'] = {'exploit': r9['B20'].value, 'active': r9['C20'].value, 'idle': r9['D20'].value, 'bd': r9['E20'].value, 'develop': r9['F20'].value}
    today['fundInj'] = {'exploit': r9['G20'].value, 'active': r9['H20'].value, 'idle': r9['I20'].value, 'bd': r9['J20'].value, 'develop': r9['K20'].value}
    today['drilling'] = {'planMonth': num(r9['B25'].value), 'dayPlan': num(r9['C25'].value), 'dayFact': num(r9['D25'].value), 'mtdPlan': num(r9['F25'].value), 'mtdFact': num(r9['G25'].value),
                         'mtdDev': num(r9['H25'].value), 'inPlanWells': r9['I25'].value, 'wellsPlanMtd': r9['K25'].value, 'wellsFactMtd': r9['L25'].value}
    idle = []
    for r in range(9, 21):
        idle.append({'l': lab(r9.cell(r, 14).value), 'n': num(r9.cell(r, 18).value), 'q': num(r9.cell(r, 19).value)})
    today['idleCauses'] = idle
    pu = []
    for r in range(22, 30):
        pu.append({'l': lab(r9.cell(r, 14).value), 'n': r9.cell(r, 18).value, 'w': clean(r9.cell(r, 19).value)})
    today['pu'] = pu
    today['reasons'] = [lab(r9.cell(r, 1).value) + ' ' + lab(r9.cell(r, 6).value) for r in range(30, 34) if r9.cell(r, 6).value]
    today['acts'] = [{'cause': lab(r9.cell(r, 2).value), 'wells': r9.cell(r, 5).value, 'q': r9.cell(r, 6).value, 'qn': r9.cell(r, 7).value, 'why': lab(r9.cell(r, 8).value)} for r in range(40, 45) if r9.cell(r, 2).value]
    today['park'] = {'left': num(r9['C57'].value), 'rvs': lab(r9['A48'].value), 'note': lab(r9['F48'].value)}
    # потери (внутр.)
    # КРС
    kr = wb9['КРС']
    crews = []
    for r in range(4, 40):
        if kr.cell(r, 2).value is None or not isinstance(kr.cell(r, 1).value, (int, float)):
            continue
        reason = lab(kr.cell(r, 6).value)
        crews.append({'n': kr.cell(r, 1).value, 'org': lab(kr.cell(r, 2).value), 'crew': lab(kr.cell(r, 3).value), 'rig': lab(kr.cell(r, 4).value),
                      'well': str(kr.cell(r, 5).value), 'reason': KK_REASON.get(reason.strip().lower(), reason),
                      'plan': lab(kr.cell(r, 7).value), 'done': lab(kr.cell(r, 8).value), 'st': lab(kr.cell(r, 9).value)})
    today['krs'] = crews
    # бурение
    br = wb9['бурение']
    rigs = []
    for r in range(6, 12):
        if br.cell(r, 2).value and isinstance(br.cell(r, 1).value, (int, float)):
            rigs.append({'contractor': lab(br.cell(r, 2).value), 'rig': lab(br.cell(r, 3).value), 'gzu': lab(br.cell(r, 4).value), 'well': str(br.cell(r, 5).value),
                         'depth': num(br.cell(r, 6).value), 'start': lab(br.cell(r, 7).value), 'end': lab(br.cell(r, 8).value), 'perDay': num(br.cell(r, 9).value),
                         'bottom': num(br.cell(r, 10).value), 'mtd': num(br.cell(r, 11).value), 'work': lab(br.cell(r, 13).value)})
    today['drillRigs'] = rigs
    # свабирование
    sw9 = wb9[' свабирование']
    sv_rows = []
    for r in range(5, 14):
        if sw9.cell(r, 2).value and sw9.cell(r, 4).value:
            sv_rows.append({'n': lab(sw9.cell(r, 2).value), 'well': sw9.cell(r, 4).value, 'gzu': lab(sw9.cell(r, 5).value), 'start': clean(sw9.cell(r, 6).value),
                            'liq': num(sw9.cell(r, 8).value), 'oil': num(sw9.cell(r, 9).value), 'wc': num(sw9.cell(r, 10).value), 'sand': num(sw9.cell(r, 11).value),
                            'cum': num(sw9.cell(r, 13).value)})
    today['swab'] = {'rows': sv_rows, 'totLiq': num(sw9['H15'].value), 'totOil': num(sw9['I15'].value)}
    # техника
    tx = wb9['Выход техники ГПУ']
    today['tech'] = {'rows': [{'l': lab(tx.cell(r, 2).value), 'plan': num(tx.cell(r, 3).value), 'fact': num(tx.cell(r, 4).value), 'dev': num(tx.cell(r, 5).value)} for r in range(4, 9) if tx.cell(r, 2).value],
                     'garage': [{'l': lab(tx.cell(r, 7).value) or 'Итого', 'plan': num(tx.cell(r, 8).value), 'fact': num(tx.cell(r, 9).value), 'dev': num(tx.cell(r, 10).value)} for r in range(4, 8)],
                     'reasons': [{'l': lab(tx.cell(r, 12).value), 'v': num(tx.cell(r, 13).value)} for r in range(1, 11) if tx.cell(r, 12).value]}
    # парогенераторы: срез на сутки
    ms = wb9['МПГУ;СПГУ']
    units = []
    cur = None
    nominal = {'МПГУ-11тн': 264, 'МПГУ-23т': 552, 'СПГУ-18тн': 432}
    for r in range(10, 168):
        a = ms.cell(r, 1).value
        if isinstance(a, str) and re.match(r'(МПГУ|СПГУ)', a.strip()):
            name = re.sub(r'\s+', ' ', a.strip())
            kind = 'МПГУ-11тн' if '11тн' in name else 'МПГУ-23т' if '23т' in name else 'СПГУ-18тн' if '18тн' in name else None
            if kind is None:
                continue
            steam_d = num(ms.cell(r, 7).value)
            units.append({'name': name, 'kind': kind, 'nominal': nominal[kind], 'steam': steam_d, 'dry': num(ms.cell(r, 5).value), 'hours': num(ms.cell(r, 8).value),
                          'where': lab(ms.cell(r, 2).value, ms.cell(r + 1, 2).value, ms.cell(r + 1, 3).value, ms.cell(r + 3, 3).value) if kind != 'МПГУ-11тн' else lab(ms.cell(r, 2).value)})
    today['units'] = units
    # --- приостановки и недовыработка пара ---
    reas = {}
    for r_ in range(30, 34):
        t_ = r9.cell(r_, 6).value
        if t_:
            reas.update(unit_reasons(str(t_)))
    hist_p = os.path.join(os.path.dirname(PLAN_FILE), 'units_hist.json')
    try:
        hist = json.load(open(hist_p, encoding='utf-8'))
    except Exception:
        hist = {}
    try:
        e1_ = r9['E1'].value
        dkey = e1_.strftime('%Y-%m-%d') if hasattr(e1_, 'strftime') else d.strftime('%Y-%m-%d')
    except Exception:
        dkey = d.strftime('%Y-%m-%d')
    # пустой рапорт (шаблон нового дня: везде нули) не считаем данными
    blank9 = sum((u['steam'] or 0) for u in units) == 0 and sum((u['hours'] or 0) for u in units) == 0
    if blank9:
        print('ВНИМАНИЕ: рапорт №9 за %s пустой (нули) - используется последний заполненный' % dkey)
    else:
        hist[dkey] = {u['name']: [u['steam'] or 0, u['hours'] or 0] for u in units}
        for k_ in sorted(hist)[:-120]:
            del hist[k_]
        json.dump(hist, open(hist_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    import statistics
    ref = {}
    for kd in ('МПГУ-11тн', 'МПГУ-23т', 'СПГУ-18тн'):
        run_ = [u['steam'] for u in units if u['kind'] == kd and (u['steam'] or 0) > 0]
        ref[kd] = statistics.median(run_) if run_ else 0
    issues = []
    for u in units:
        mnum = re.search(r'№\s*(\d+)', u['name'])
        no = int(mnum.group(1)) if mnum else None
        grp = u['name'][:4].upper()
        why = reas.get((grp, no))
        st = u['steam'] or 0
        rf = ref[u['kind']]
        if st <= 0:
            status = 'stop'
        elif rf and st < rf * 0.95:
            status = 'low'
        else:
            continue
        since, est, days = None, False, None
        if status == 'stop':
            # по накопленной истории сводок
            prev = None
            for k_ in sorted(hist, reverse=True):
                hv = hist[k_].get(u['name'])
                if hv is None:
                    continue
                if hv[0] > 0 and hv[1] > 0:
                    prev = k_
                    break
            if prev:
                since = (dt.date.fromisoformat(prev) + dt.timedelta(days=1)).isoformat()
            else:
                # оценка по падению суммарной закачки группы в текущем месяце
                tot = None
                try:
                    tot = gens[grp][month][0]['v'][:day] if grp in gens else None
                except Exception:
                    tot = None
                if tot and rf:
                    for j in range(len(tot) - 2, -1, -1):
                        if tot[j] is not None and tot[-1] is not None and tot[j] >= tot[-1] + rf * 0.5:
                            since = dt.date(d.year, month, j + 2).isoformat()
                            est = True
                            break
            if since:
                days = (d.date() - dt.date.fromisoformat(since)).days + 1
        issues.append({'name': u['name'], 'kind': u['kind'], 'status': status, 'steam': st, 'ref': rf, 'loss': round(max(0, rf - st), 0), 'hours': u['hours'],
                       'dry': u['dry'], 'why': why, 'since': since, 'est': est, 'days': days})
    today['unitIssues'] = issues
    D['liq'] = parse_liq(wb8['Qж.'], month, day) if 'Qж.' in wb8.sheetnames else {}
    units8 = parse_units(wb8, month, day, d.year)
    for u8 in units8:
        u8['_year'] = d.year
        u8['st'] = unit_status(u8, month, day)
        u8.pop('_year', None)
        wr = reas.get(('СПГУ' if u8['kind'].startswith('СПГУ') else 'МПГУ', u8['no']))
        if wr:
            u8['why'] = wr
            u8['whyDate'] = dkey
    D['units'] = units8
    D['idleG'] = parse_idle_gzu(wb8)
    D['gas'] = parse_gas(wb8, month, day, d.year)
    D['notes'] = parse_sheet_notes(wb8, month, day, d.year)
    D['gasPlan'] = {'assoc': PLAN.get('gas_assoc'), 'kal_dog': PLAN.get('gas_kal_dog'), 'kal_otm': PLAN.get('gas_kal_otm')}
    D['wx'] = parse_wx(wb8, month, day, d.year)
    D['ind'] = parse_ind(wb8)
    today['ppg3'] = {'steam': num(ms['B4'].value), 'mtd': num(ms['C4'].value), 'volga': num(ms['B5'].value), 'volgaMtd': num(ms['C5'].value), 'pressure': num(ms['B6'].value)}
    today['ppgSpguTotals'] = {'mpgu': num(ms['G30'].value), 'mpgu23': num(ms['G63'].value), 'spgu': num(ms['G168'].value), 'collPPG': num(ms['G169'].value)}
    last_p = os.path.join(os.path.dirname(PLAN_FILE), 'today_last.json')
    d9key = dkey
    if blank9:
        try:
            last = json.load(open(last_p, encoding='utf-8'))
            today = last['today']
            today['stale'] = last['date']
            today['blankDate'] = d9key
            d9key = last['date']
        except Exception:
            today['blankDate'] = d9key
    else:
        json.dump({'date': d9key, 'today': today}, open(last_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    D['today'] = today
    # причины отклонений из рапорта (лист «Добыча», строки 30-33, текст в F:S) — копим по датам
    rs_p = os.path.join(os.path.dirname(PLAN_FILE), 'reasons.json')
    try:
        RS = json.load(open(rs_p, encoding='utf-8'))
    except Exception:
        RS = {}
    if dkey:
        ent = {}
        for k_, r_ in (('oil', 30), ('gas', 31), ('inj', 32), ('drill', 33)):
            parts = []
            v_ = r9.cell(r_, 6).value
            if v_ not in (None, ''):
                parts.append(re.sub(r'\s+', ' ', str(v_)).strip())
            for c_ in r9[r_][:19]:
                if c_.comment and c_.comment.text.strip():
                    parts.append(ru_note(c_.comment.text))
            ent[k_] = ' | '.join(x for x in parts if x and x not in ('0', '0.0'))
        if any(ent.values()) or dkey not in RS:
            RS[dkey] = ent
        json.dump(RS, open(rs_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    D['reasons'] = RS
    # количество бригад (рапорт № 9, «Итого: ПУ») - копим по датам (за месяц в рапорте нет)
    try:
        cr_p = os.path.join(os.path.dirname(PLAN_FILE), 'crews.json')
        try:
            CR = json.load(open(cr_p, encoding='utf-8'))
        except Exception:
            CR = {}
        if dkey:
            for row_ in r9.iter_rows(min_row=20, max_row=40, min_col=10, max_col=22):
                lb_ = next((str(c_.value) for c_ in row_ if isinstance(c_.value, str) and re.match(r'^\s*Итого:?\s*ПУ', c_.value, re.I)), None)
                if lb_:
                    v_ = next((c_.value for c_ in row_ if isinstance(c_.value, (int, float)) and not isinstance(c_.value, bool)), None)
                    if v_ is not None:
                        CR[dkey] = int(v_)
                    break
            json.dump(CR, open(cr_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        try:   # файл «Баланс КПРС»: столбец L по дням (данные за все месяцы); при совпадении даты он точнее рапорта
            KP = json.load(open(os.path.join(os.path.dirname(PLAN_FILE), 'kprs.json'), encoding='utf-8'))
            for k_, v_ in KP.items():
                if v_ and v_ > 0:
                    CR[k_] = int(v_)
        except Exception:
            pass
        D['crews'] = CR
    except Exception as e_:
        D['crews'] = {}
        print('crews: не прочитано:', e_)
    # снижающий фонд (откл. от техрежима -1,5 т и больше): лист «Динамика по снижающего фонда», столбцы A (дата), B (скв.), C (Qж), D (Qн)
    try:
        wsn = wb8['Динамика по снижающего фонда']
        SN = {}
        for row_ in wsn.iter_rows(min_row=4, max_col=4):
            d_ = row_[0].value
            if hasattr(d_, 'year') and d_.year == D['meta']['year']:
                n_, q_, o_ = row_[1].value, row_[2].value, row_[3].value
                if all(isinstance(x_, (int, float)) for x_ in (n_, q_, o_)):
                    SN.setdefault(d_.month, {})[d_.day] = (int(n_), round(-q_, 1), round(-o_, 1))
        D['snizh'] = {m_: {k_: [dd_.get(i_, (None,) * 3)[j_] for i_ in range(1, max(dd_) + 1)]
                           for j_, k_ in enumerate(('n', 'q', 'o'))} for m_, dd_ in SN.items()}
    except Exception as e_:
        D['snizh'] = {}
        print('снижающий фонд: не прочитан:', e_)
    # пуск и остановка скважин по дням (лист «пуск и остановка скв.»): история с 1 января
    try:
        ws_ps = wb9['пуск и остановка скв.']
        ss_p = os.path.join(os.path.dirname(PLAN_FILE), 'startstop.json')
        try:
            SS = json.load(open(ss_p, encoding='utf-8'))
        except Exception:
            SS = {}
        _n9 = lambda v: float(v) if isinstance(v, (int, float)) else 0.0
        cur = None
        for row in ws_ps.iter_rows(min_row=6, max_col=17):
            a_, b_ = row[0].value, row[1].value
            if hasattr(a_, 'strftime'):
                cur = {'dt': a_.strftime('%Y-%m-%d'), 'c': [], 't': ''}
            if cur is None:
                continue
            tx_ = row[13].value
            if isinstance(tx_, str) and tx_.strip():
                cur['t'] = re.sub(r'\s+', ' ', tx_).strip()
            if b_ == 'ВСЕГО':
                cur['tot'] = [_n9(row[2].value), _n9(row[6].value), _n9(row[8].value), _n9(row[12].value)]
                dt_ = cur['dt']
                if dt_ <= dkey and (cur['tot'][0] or cur['tot'][2] or cur['t']):
                    SS[dt_] = {'p': [int(cur['tot'][0]), round(cur['tot'][1], 1)], 's': [int(cur['tot'][2]), round(cur['tot'][3], 1)],
                               'c': [[int(x[0]), round(x[1], 1), int(x[2]), round(x[3], 1)] for x in cur['c']], 't': cur['t']}
                cur = None
            elif isinstance(b_, str) and b_.startswith('ЦЕХ'):
                cur['c'].append([_n9(row[2].value), _n9(row[6].value), _n9(row[8].value), _n9(row[12].value)])
        json.dump(SS, open(ss_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        D['startStop'] = SS
        for dt_, e_ in SS.items():
            if e_.get('t'):
                D['notes'].setdefault('oil', {}).setdefault(dt_, []).append('Пуск/остановка скважин: ' + e_['t'])
    except KeyError:
        D['startStop'] = {}
    for dt_, e_ in RS.items():
        if e_.get('oil'):
            D['notes'].setdefault('oil', {})[dt_] = [e_['oil']]
        if e_.get('inj'):
            D['notes'].setdefault('steam', {})[dt_] = [e_['inj']]
        if e_.get('gas'):
            L_ = D['notes']['gas'].setdefault(dt_, [])
            if ('Рапорт: ' + e_['gas']) not in L_:
                L_.append('Рапорт: ' + e_['gas'])
    try:
        e1 = r9['E1'].value
        D['meta']['d9'] = d9key
    except Exception:
        D['meta']['d9'] = None

    # текущий месяц: обрезаем будущие дни (в источнике там нули/формулы)
    def cut(o, in_cur=False):
        if isinstance(o, dict):
            for k, v in o.items():
                if str(k) == str(month) and isinstance(v, (dict, list)):
                    cut(v, True)
                elif k in ('v', 'w', 'q') and in_cur and isinstance(v, list):
                    del v[day:]
                elif k == 'daily' or k == '_labels':
                    cut(v, in_cur)
                elif isinstance(v, (dict, list)):
                    cut(v, in_cur)
                elif isinstance(v, list):
                    pass
        elif isinstance(o, list):
            for x in o:
                if isinstance(x, (dict, list)):
                    cut(x, in_cur)

    for key in ('fundProd', 'fundInj', 'idleProd', 'idleInj', 'inj', 'volgaBal', 'ozpvBal', 'chem'):
        cut(D[key])
    for key in ('exploit', 'active', 'bd', 'develop', 'working', 'idle', 'idleLiquid', 'idleOil', 'idleTx', 'idleTxLiq', 'idleTxOil', 'idleTg', 'idleTgLiq', 'idleTgOil'):
        del D['fundProd'][month][key][day:]
    for g in D['gens'].values():
        cut(g)
    for s in D['series'].values():
        if 'daily' in s and month in s['daily']:
            del s['daily'][month][day:]

    json.dump(D, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # ---------- самопроверка относительно еженедельного отчёта ----------
    print('Дата:', D['meta']['date'])
    for k, v in summary.items():
        print(k, v)


if __name__ == '__main__':
    main()
