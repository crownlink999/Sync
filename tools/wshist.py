# -*- coding: utf-8 -*-
"""Разбор текстовых историй Well Status (замеры Qж, Ндин, %обв, T град).
Формат ячейки: токены через запятую (иногда точку): год ('2026', '2026г', '2026.Я'), буква месяца (Я Ф М А М И И А С О Н Д,
встречаются латинские двойники A C H M O), число = значение за очередной день месяца ('91/96' = два замера в день -> берём последний,
'95?' = сомнительное), прочее = событие, привязанное к текущему дню (ув.об=230, прс, колл, откл, пуск, ПНС5164ув.шт=14↑16(11.05), внс1087-60↓30)."""
import re, datetime as dt, calendar

LAT = {'A': 'А', 'C': 'С', 'H': 'Н', 'M': 'М', 'O': 'О', 'B': 'В', 'E': 'Е', 'K': 'К', 'P': 'Р', 'T': 'Т', 'X': 'Х'}
MON = 'ЯФМАМИИАСОНД'
YR = re.compile(r'^(\d{4})\s*г?$')
NUM = re.compile(r'^(\d+(?:[.]\d+)?)(?:/(\d+(?:[.]\d+)?))?[?г]?$')


def _norm_tok(t):
    t = t.strip()
    if len(t) == 1 and t in LAT:
        t = LAT[t]
    return t


def tokenize(s):
    s = re.sub(r'\s+', ' ', str(s))
    s = s.replace('，', ',')
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part:
            continue
        # «2026.Я», «2024.Я.ув.об», «М.18», «И.97», «Н.11»: точка после года/буквы-месяца отделяет следующий токен
        m = re.match(r'^(\d{4})г?[.\-](.+)$', part)
        if m:
            out.append(m.group(1)); part = m.group(2).strip()
        while True:
            m = re.match(r'^([ЯФМАИСОНДAСHMO])\.(.+)$', part)
            if m and (m.group(2)[0].isdigit() or m.group(2)[0].isalpha()) and len(m.group(1)) == 1:
                out.append(m.group(1)); part = m.group(2).strip()
                m2 = re.match(r'^(\d{4})г?[.\-](.+)$', part)
                if m2:
                    out.append(m2.group(1)); part = m2.group(2).strip()
                continue
            break
        out.append(part)
    return out


def parse(s, end_date=None):
    """-> список записей {y,m,d,v,ev:[...]} по порядку; если задан end_date — даты сверяются/сдвигаются так,
    чтобы последняя запись попала на end_date (история пишется от начала к концу и заканчивается последним замером)."""
    if not isinstance(s, str) or not s.strip():
        return []
    rec = []
    y = None
    mi = -1
    d = 0
    pend = []
    noyear = False
    if end_date is not None and not any(YR.match(_norm_tok(t)) or re.match(r'^\d{4}-[ЯФМАИСОНД]$', _norm_tok(t)) for t in tokenize(s)):
        noyear = True; y = 0
    for t0 in tokenize(s):
        t = _norm_tok(t0)
        m = YR.match(t)
        if m:
            y = int(m.group(1)); mi = -1; d = 0; continue
        m2 = re.match(r'^(\d{4})-([ЯФМАИСОНД])$', t)
        if m2:
            y = int(m2.group(1)); mi = -1; d = 0; t = m2.group(2)
        if len(t) == 1 and t in 'ЯФМАИСОНД':
            nxt = -1
            for i in range(max(0, mi + 1), 12):
                if MON[i] == t:
                    nxt = i; break
            if nxt == -1:
                nxt = MON.index(t)
                if y is not None and mi >= 0:
                    y += 1   # перескок через конец года без метки года
            mi = nxt; d = 0; continue
        m = NUM.match(t)
        if m and y is not None and mi >= 0:
            v = float(m.group(2) or m.group(1))
            d += 1
            rec.append({'y': y, 'm': mi + 1, 'd': d, 'v': v, 'ev': pend}); pend = []
            continue
        if t in ('0', '0.0'):
            if y is not None and mi >= 0:
                d += 1
                rec.append({'y': y, 'm': mi + 1, 'd': d, 'v': 0.0, 'ev': pend}); pend = []
            continue
        # событие
        if rec and not (pend):
            rec[-1]['ev'].append(t)
        else:
            pend.append(t)
    if pend and rec:
        rec[-1]['ev'].extend(pend)
    if noyear and rec:
        # год неизвестен: последняя запись = end_date; считаем назад по смене месяцев
        last = rec[-1]
        shift = end_date.year - last['y']
        for x in rec:
            x['y'] += shift
        # если последняя запись по месяцу позже end_date (перескок) — сдвигаем на год назад
        if dt.date(last['y'], last['m'], 1) > end_date.replace(day=1):
            for x in rec:
                x['y'] -= 1
    return rec


def to_dates(rec):
    out = []
    for r in rec:
        try:
            nd = calendar.monthrange(r['y'], r['m'])[1]
            if r['d'] <= nd:
                out.append((dt.date(r['y'], r['m'], r['d']), r))
        except Exception:
            pass
    return out


# ---------- классификация событий (правила из индекса пользователя + расширение) ----------
CAUSES = [
    ('mech', 'Механика / нет подачи', r'проп\.?кл|гдм.?проп|^нп\.?$|нет\s*подач|заклин|снр|ост\.опрс|пес\.в\.нас|проп\.нкт|пров.?проп|клапан|откач|рев\.сч|дрожени',
     'ГДМ и динамограмма; при подтверждении — ПРС: замена клапанной пары, шаблонирование, проверка хода штока.'),
    ('aspo', 'Парафин / АСПО', r'(?:^|[\s,.])огв(?:$|[\s,.])|выс\.темп|аспо|нп\.ост|^нп$|^нп[.\s]|пров\.обр',
     'Горячая промывка / термообработка, проверить дозировку ингибитора АСПО.'),
    ('mode', 'Снижение режима', r'ум\.ч\/к|ум\.шт|ум\.об|ум\.чк|сн\.шт|сн\.чрп|ум\.зак|ост\.рег',
     'Проверить, не снижен ли режим без необходимости; подобрать СПМ/ход по притоку, снять динамограмму.'),
    ('power', 'Отключения э/э', r'откл[.\-]?эл|ост\.э\.э|план\.откл|ав\.откл|авар\.откл|^откл',
     'Эскалировать энергетикам: кабельная линия, ячейка, ВЛ; фиксировать часы простоя.'),
    ('coll', 'Коллектор / сбор', r'^колл|колл\s|сб\.раб',
     'Промывка/продувка коллектора, согласовать с оператором ДНС/ГЗУ.'),
    ('wo', 'Недавний ремонт / пуск', r'прс|пкрс|крс|опрс|пуск|в\/л\b',
     'Контроль вывода на режим: ГДМ через 7–14 сут, динамограмма, сверка Qж с режимом.'),
    ('ppd', 'Режим нагнетательных рядом', r'(пнс|внс)\s*\d+|чзпв|\bзак\.|ув\.реж\.зак|ум\.реж\.зак',
     'Сопоставить изменение закачки в соседних нагнетательных с реакцией по скважине; при перекомпенсации — снизить, при недокомпенсации — поднять.'),
    ('rpm', 'Увеличение оборотов', r'ув\.об|ув\.ч\/к|ув\.шт',
     'Обороты увеличивали — оценить прирост Qж и уровень; риск срыва подачи при низком погружении.'),
]
import re as _re
_CRX = [(k, n, _re.compile(rx, _re.I), rec) for k, n, rx, rec in CAUSES]


def classify(events):
    txt = ' | '.join(events)
    return [c[0] for c in _CRX if c[2].search(txt)]


def analyze(dated, rep, wc_now=None):
    """dated: [(date, rec)], rep: дата среза. -> компактный словарь анализа падения/событий"""
    import statistics, datetime as dt
    if not dated:
        return None
    if (rep - dated[-1][0]).days > 10:      # история не доходит до среза — тренд не считаем
        return {'old': (rep - dated[-1][0]).days}
    last60 = dated[-60:]
    vals = [r['v'] for _, r in last60]
    nz_base = [r['v'] for d, r in dated[-70:-8] if r['v'] > 0]
    tail = [v for v in vals[-5:] if v is not None]
    q5 = sum(tail) / len(tail) if tail else 0
    base = statistics.median(nz_base) if len(nz_base) >= 10 else None
    out = {'base': round(base, 1) if base else None, 'q5': round(q5, 1)}
    drop = None
    if base and base >= 3:
        drop = (q5 - base) / base * 100
        out['dr'] = round(drop)
        # с какого дня значения ниже 85% базы подряд до конца
        n = 0
        for d, r in reversed(dated):
            if r['v'] < base * 0.85:
                n += 1
            else:
                break
        if n and drop <= -15 and (dated[-1][0] - dated[-n][0]).days <= n * 2 + 3:
            out['dd'] = dated[-n][0].isoformat()
            out['dn'] = n
        # рост
        if drop >= 15:
            out['up'] = 1
    cut = rep - dt.timedelta(days=45)
    ev = [(d, e) for d, r in dated if d >= cut for e in r['ev']]
    out['ev'] = [[d.strftime('%d.%m'), e[:60]] for d, e in ev[-8:]]
    # причины: события за 14 суток до начала падения и последние 30 суток
    if out.get('dd'):
        d0 = dt.date.fromisoformat(out['dd'])
        near = [e for d, e in ev if d0 - dt.timedelta(days=14) <= d <= rep]
    else:
        near = [e for d, e in ev if d >= rep - dt.timedelta(days=30)]
    out['cz'] = classify(near)
    return out
