#!/usr/bin/env python3
"""Оркестратор сборки: файлы из inbox (присланы с рабочего ПК) -> data.json + data/wellstatus.json + version.json

    python3 tools/build_all.py <папка inbox/input> [<корень репозитория>=.]

Тип файла определяется ПО СОДЕРЖИМОМУ (имена на ПК бывают любые):
    сводка №8  - лист '1-Мәліметтер'
    сводка №9  - листы 'Добыча' и 'КРС'
    Well Status - лист 'TOTAL WELLS'
    план года   - лист 'Добыча Сдача '  (необязателен, план лежит в data/plan.json)
Если одного типа несколько файлов - берётся с самой свежей датой внутри файла.
Большие файлы приходят кусками name.xlsx.part001of002 - склеиваются здесь.
Если какого-то файла нет - соответствующая часть данных остаётся прежней (из репозитория), в version.json пишется предупреждение.
"""
import shutil
import sys, os, re, json, glob, shutil, subprocess, tempfile, datetime as dt, collections
import openpyxl

INBOX = sys.argv[1]
ROOT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else '.')
TOOLS = os.path.join(ROOT, 'tools')
TZ = dt.timezone(dt.timedelta(hours=5))
warns = []


def log(*a):
    print(*a, flush=True)


# ---------- 1. собрать файлы (склеить части) ----------
tmp = tempfile.mkdtemp(prefix='svodki_')
files = []   # (путь, исходное имя)
if os.path.isdir(INBOX):
    allf = [p for p in glob.glob(os.path.join(INBOX, '**', '*'), recursive=True) if os.path.isfile(p)]
    parts = collections.defaultdict(dict)
    for p in allf:
        name = os.path.basename(p)
        m = re.match(r'^(.*)\.part(\d+)of(\d+)$', name)
        if m:
            parts[(os.path.dirname(p), m.group(1), int(m.group(3)))][int(m.group(2))] = p
        elif re.search(r'\.(xlsx|xlsm)$', name, re.I) and not name.startswith('~$'):
            files.append((p, name))
    for (d, base, total), got in parts.items():
        if sorted(got) != list(range(1, total + 1)):
            warns.append('файл %s пришёл не полностью (%d из %d частей) - пропущен' % (base, len(got), total))
            continue
        dst = os.path.join(tmp, '%d_%s' % (len(files), base.replace('/', '_')))
        with open(dst, 'wb') as out:
            for i in range(1, total + 1):
                with open(got[i], 'rb') as f:
                    shutil.copyfileobj(f, out)
        files.append((dst, base))
log('файлов во входящей папке:', len(files))

# ---------- 2. определить тип и дату ----------
found = collections.defaultdict(list)    # type -> [(date, path, name)]
for path, name in files:
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        sn = set(wb.sheetnames)
        d = None
        if '1-Мәліметтер' in sn:
            typ = 'f8'
            ws = wb['1-Мәліметтер']
            d = ws['AL1'].value
        elif 'TOTAL WELLS' in sn:
            typ = 'ws'
            d = wb['TOTAL WELLS']['A1'].value
        elif 'Динамика' in sn and any(n.startswith('Свод прибрежка') for n in sn):
            typ = 'coast'
            ws = wb['Динамика']
            d = None
            for r in ws.iter_rows(min_row=4, max_col=3, values_only=True):
                if isinstance(r[0], dt.datetime) and r[2] is not None:
                    d = r[0]
        elif 'Свод' in sn and 'Приход газа' in sn and 'Расход газа' in sn:
            typ = 'gasrep'
        elif 'Көтеру қондырғы барлық саны' in sn and 'Желтоқсан' in sn:
            typ = 'kprs'
        elif 'Январь' in sn and 'Декабрь' in sn:
            typ = 'ctvs'
        elif len(sn) == 1 and str(wb[wb.sheetnames[0]]['B3'].value or '').startswith('МПГУ-23/'):
            typ = 'gasu'
        elif 'west' in sn and 'center PTV-2' in sn:
            typ = 'sect'
            d = wb['west']['A1'].value
        elif 'Добыча' in sn and 'КРС' in sn:
            typ = 'f9'
            d = wb['Добыча']['E1'].value
        elif 'Добыча Сдача ' in sn:
            typ = 'plan'
        else:
            log('  ? не опознан:', name, sorted(sn)[:6])
            continue
        wb.close()
        d = d.date() if isinstance(d, dt.datetime) else None
        if typ == 'f8':
            ym = re.search(r'(20\d\d)\s*ж', name)
            if ym and d and int(ym.group(1)) > d.year:
                warns.append('файл «%s» - пустой шаблон следующего года (дата в нём %s), пропущен; пришлите сводку № 8 за текущий год' % (name, d))
                continue
        log('  %-5s %s  дата %s' % (typ, name, d))
        found[typ].append((d or dt.date.min, os.path.getmtime(path), path, name))
    except Exception as e:
        warns.append('не удалось прочитать %s: %s' % (name, e))

best = {}
for typ, lst in found.items():
    lst.sort(key=lambda x: (x[0], x[1]))
    best[typ] = lst[-1]
    if len(lst) > 1:
        log('  несколько файлов типа %s - взят %s (%s)' % (typ, lst[-1][3], lst[-1][0]))


# ---------- слияние с прежними данными при смене года (ничего не теряем) ----------
def _jl(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return None


def merge_kprs(old, new):
    out = dict(old or {}); out.update(new); return dict(sorted(out.items()))


def merge_sections(old, new):
    if not old or not old.get('secs'):
        return new
    om = {x['id']: x for x in old['secs']}
    for x in new['secs']:
        o = om.get(x['id'])
        if not o:
            continue
        idx = {d: i for i, d in enumerate(o['d'])}
        nd = set(x['d'])
        keep = [d for d in o['d'] if d not in nd]
        if not keep:
            continue
        alld = sorted(set(o['d']) | nd)
        nix = {d: i for i, d in enumerate(x['d'])}
        def col(arr_o, arr_n):
            res = []
            for d in alld:
                if d in nix and arr_n is not None and nix[d] < len(arr_n):
                    res.append(arr_n[nix[d]])
                elif d in idx and arr_o is not None and idx[d] < len(arr_o):
                    res.append(arr_o[idx[d]])
                else:
                    res.append(None)
            return res
        keys = set(x['v']) | set(o['v'])
        x['v'] = {k: col(o['v'].get(k), x['v'].get(k)) for k in keys}
        x['d'] = alld
        x['start'] = min(x.get('start') or alld[0], o.get('start') or alld[0])
        x['end'] = max(x.get('end') or alld[-1], o.get('end') or alld[-1])
    new['asof'] = max([x['d'][-1] for x in new['secs'] if x['d']] or [new.get('asof')])
    return new


def merge_gasunits(old, new):
    if not old or not old.get('units'):
        return new
    d0o = dt.date.fromisoformat(old['d0']); d0n = dt.date.fromisoformat(new['d0'])
    if d0n <= d0o:
        return new
    gap = (d0n - d0o).days
    ou = {u['id']: u for u in old['units']}
    for u in new['units']:
        o = ou.get(u['id'])
        pre = list((o['v'] if o else [])[:gap])
        pre += [None] * (gap - len(pre))
        u['v'] = pre + list(u['v'])
    new['d0'] = old['d0']; new['year'] = d0o.year
    return new



# ---------- 3. сборка ----------
def run(cmd):
    log('$', ' '.join(os.path.basename(c) if os.path.sep in c else c for c in cmd))
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout or '') + (r.stderr or '')
    log('\n'.join('   ' + l for l in out.strip().splitlines()[-14:]))
    return r.returncode == 0


ver_old = {}
vp = os.path.join(ROOT, 'version.json')
if os.path.exists(vp):
    try:
        ver_old = json.load(open(vp, encoding='utf-8'))
    except Exception:
        ver_old = {}
src = dict(ver_old.get('src', {}))

if 'kprs' in best:   # бригады КПРС по дням: строим ДО сводок № 8/№ 9, их собирает build_data
    kp = os.path.join(ROOT, 'data', 'kprs.json')
    if run([sys.executable, '-I', os.path.join(TOOLS, 'build_kprs.py'), best['kprs'][2], kp + '.new']):
        _n = _jl(kp + '.new'); _o = _jl(kp)
        if _n is not None and _o:
            json.dump(merge_kprs(_o, _n), open(kp + '.new', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        os.replace(kp + '.new', kp)
        src['kprs'] = {'name': best['kprs'][3], 'date': str(best['kprs'][0])}
    else:
        warns.append('баланс КПРС: ошибка чтения (прежние данные оставлены)')
        try:
            os.remove(kp + '.new')
        except OSError:
            pass

if 'f8' in best and 'f9' in best:
    plan = best['plan'][2] if 'plan' in best else '-'
    ok = run([sys.executable, '-I', os.path.join(TOOLS, 'build_data.py'), best['f8'][2], best['f9'][2], plan, os.path.join(ROOT, 'data.json.new')])
    if ok:
        # архив года: при переходе на новый год (и в последние дни декабря) сохраняем data.json прошлого года,
        # чтобы периоды «3/6/12 мес.» на сайте работали через границу года
        try:
            newj = json.load(open(os.path.join(ROOT, 'data.json.new'), encoding='utf-8'))
            curp = os.path.join(ROOT, 'data.json')
            oldj = json.load(open(curp, encoding='utf-8')) if os.path.exists(curp) else None
            ad = os.path.join(ROOT, 'data', 'archive'); os.makedirs(ad, exist_ok=True)
            if oldj and oldj['meta']['year'] < newj['meta']['year']:
                ap = os.path.join(ad, '%d.json' % oldj['meta']['year'])
                if not os.path.exists(ap):
                    shutil.copyfile(curp, ap); log('  архив года %d сохранён' % oldj['meta']['year'])
            if newj['meta']['month'] == 12 and newj['meta']['day'] >= 30:
                shutil.copyfile(os.path.join(ROOT, 'data.json.new'), os.path.join(ad, '%d.json' % newj['meta']['year']))
                log('  снимок года %d обновлён' % newj['meta']['year'])
        except Exception as e:
            warns.append('архив года: %s' % e)
        os.replace(os.path.join(ROOT, 'data.json.new'), os.path.join(ROOT, 'data.json'))
        src['f8'] = {'name': best['f8'][3], 'date': str(best['f8'][0])}
        src['f9'] = {'name': best['f9'][3], 'date': str(best['f9'][0])}
    else:
        warns.append('сводки №8/№9: ошибка сборки (data.json оставлен прежним)')
else:
    miss = [n for n, t in (('№8', 'f8'), ('№9', 'f9')) if t not in best]
    if miss:
        warns.append('нет файла сводки ' + ', '.join(miss) + ' - показаны прежние данные')

if 'ws' in best:
    ok = run([sys.executable, '-I', os.path.join(TOOLS, 'build_wellstatus.py'), best['ws'][2], os.path.join(ROOT, 'data', 'wellstatus.json.new')])
    if ok:
        os.replace(os.path.join(ROOT, 'data', 'wellstatus.json.new'), os.path.join(ROOT, 'data', 'wellstatus.json'))
        src['ws'] = {'name': best['ws'][3], 'date': str(best['ws'][0])}
    else:
        warns.append('Well Status: ошибка сборки или сверка не сошлась (прежние данные оставлены)')
        try:
            os.remove(os.path.join(ROOT, 'data', 'wellstatus.json.new'))
        except OSError:
            pass
else:
    warns.append('нет файла Well Status - вкладка «Скважины» показывает прежние данные')

if 'coast' in best:
    cp = os.path.join(ROOT, 'data', 'coast.json')
    ok = run([sys.executable, '-I', os.path.join(TOOLS, 'build_coast.py'), best['coast'][2], cp + '.new'])
    if ok:
        os.replace(cp + '.new', cp)
        src['coast'] = {'name': best['coast'][3], 'date': str(best['coast'][0])}
    else:
        warns.append('прибрежка: ошибка сборки (прежние данные оставлены)')
        try:
            os.remove(cp + '.new')
        except OSError:
            pass

if 'sect' in best:
    sp = os.path.join(ROOT, 'data', 'sections.json')
    ok = run([sys.executable, '-I', os.path.join(TOOLS, 'build_sections.py'), best['sect'][2], sp + '.new'])
    if ok:
        _n = _jl(sp + '.new'); _o = _jl(sp)
        if _n and _o:
            json.dump(merge_sections(_o, _n), open(sp + '.new', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        os.replace(sp + '.new', sp)
        src['sect'] = {'name': best['sect'][3], 'date': str(best['sect'][0])}
    else:
        warns.append('сводка по участкам: ошибка сборки (прежние данные оставлены)')
        try:
            os.remove(sp + '.new')
        except OSError:
            pass

for typ_, tool_, out_ in (('gasu', 'build_gasunits.py', 'gasunits.json'), ('ctvs', 'build_ctvs.py', 'ctvs.json')):
    if typ_ in best:
        op = os.path.join(ROOT, 'data', out_)
        ok = run([sys.executable, '-I', os.path.join(TOOLS, tool_), best[typ_][2], op + '.new'])
        if ok:
            _n = _jl(op + '.new'); _o = _jl(op)
            if typ_ == 'gasu' and _n and _o:
                json.dump(merge_gasunits(_o, _n), open(op + '.new', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            if typ_ == 'ctvs' and _n and _o and _o.get('year') and _o.get('year') != _n.get('year'):
                _ad = os.path.join(ROOT, 'data', 'archive'); os.makedirs(_ad, exist_ok=True)
                shutil.copyfile(op, os.path.join(_ad, 'ctvs-%s.json' % _o['year'])); log('  архив ЦТВС %s сохранён' % _o['year'])
            os.replace(op + '.new', op)
            src[typ_] = {'name': best[typ_][3], 'date': str(best[typ_][0])}
        else:
            warns.append('%s: ошибка сборки (прежние данные оставлены)' % out_)
            try:
                os.remove(op + '.new')
            except OSError:
                pass

now = dt.datetime.now(TZ)
json.dump({'built': now.strftime('%Y-%m-%d %H:%M'), 'inbox': os.environ.get('INBOX_SHA', ''), 'src': src, 'warn': warns}, open(vp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.rmtree(tmp, ignore_errors=True)
log('предупреждения:', warns or 'нет')
