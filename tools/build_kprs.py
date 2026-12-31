# -*- coding: utf-8 -*-
"""Баланс КПРС К.Қ уақыттары 2026 ж.xlsx (листы-месяцы) -> data/kprs.json
Берём столбец L «Барлық К.Қондырғы саны» (количество бригад/подъёмников КПРС) по дням, строки с датой в A. Нули (будущие дни) пропускаем."""
import sys, json, datetime
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, data_only=True)
out = {}
for ws in wb.worksheets:
    if 'Қондырғы саны' not in str(ws.cell(1, 12).value or ''):
        continue
    for r in range(3, ws.max_row + 1):
        a, v = ws.cell(r, 1).value, ws.cell(r, 12).value
        if isinstance(a, datetime.datetime) and isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
            out[a.strftime('%Y-%m-%d')] = int(round(v))
if not out:
    raise SystemExit('нет данных в столбце L')
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
print('kprs: дней', len(out), min(out), max(out))
