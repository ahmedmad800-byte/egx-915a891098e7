#!/usr/bin/env python3
"""وصل آخر 10 جلسات (29/11 → 10/12/2026) على نهاية hist2019.json.

hist2019 معدّل رجعيًا (اندماج POUL 3.6873 + كوبون 1.2346) وبيقف عند 26/11/2026.
سلسلة التطبيق (data.js + prices.json) خام. بعد 26/11 مفيش حدث رأسمالي، فأساس
السلسلتين واحد هناك والقيمة بتتطابق (26/11: 6.83 في الاتنين) — فالوصل آمن.

بيضيف c/h/l للجلسات العشرة لكل سهم موجود في hist2019، وبيحدّث e لـ2026-12-10.
idempotent: لو e اتحدّث قبل كده بيقف.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626', 'hist2019.json')
PJ = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626', 'prices.json')
DJ = os.path.join(ROOT, 'data.js')
END = '2026-12-10'


def app_series():
    src = open(DJ, encoding='utf-8').read()
    i = src.index('const EGXD=')
    d, _ = json.JSONDecoder().raw_decode(src[i + len('const EGXD='):])
    days = {}
    dates = d['dates']
    for k, day in enumerate(dates):
        for t, v in d['px'].items():
            days.setdefault(day, {})[t] = v
            # keep column access by index below
    pj = json.load(open(PJ, encoding='utf-8'))['days']
    out = {}  # t -> list of (date, c, h, l)
    for t in d['px']:
        rows = []
        for k, day in enumerate(dates):
            px = d['px'][t]
            if px['c'][k] is not None:
                rows.append((day, px['c'][k], px['h'][k], px['l'][k]))
        for day in sorted(pj):
            row = pj[day]['s'].get(t)
            if row:
                rows.append((day, row['c'], row['h'], row['l']))
        out[t] = rows
    return out


def main():
    h = json.load(open(H, encoding='utf-8'))
    ser = app_series()
    new_days = sorted({d for rows in ser.values() for d, *_ in rows if d > '2026-11-26'})
    print('sessions to append:', new_days)
    changed = 0
    for t, p in h['s'].items():
        if p['e'] >= END:
            continue
        add = [r for r in ser[t] if r[0] > '2026-11-26']
        assert [r[0] for r in add] == new_days, (t, [r[0] for r in add])
        for _, c, hi, lo in add:
            p['c'].append(c); p['h'].append(hi); p['l'].append(lo)
        p['e'] = END
        changed += 1
    print('tickers appended:', changed)
    json.dump(h, open(H, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # ---- verification
    h2 = json.load(open(H, encoding='utf-8'))
    print(f"\n{'t':6}{'len':>6}{'e':>13}{'seam 26/11':>11}{'seam 29/11':>11}{'seam%':>8}{'max|chg|':>10}  at")
    for t, p in h2['s'].items():
        c = p['c']; n = len(c)
        seam_i = n - len(new_days) - 1
        a, b = c[seam_i], c[seam_i + 1]
        mx, mxi = 0, 0
        for i in range(1, n):
            if c[i - 1] and c[i]:
                r = abs(c[i] / c[i - 1] - 1)
                if r > mx:
                    mx, mxi = r, i
        print(f"{t:6}{n:6}{p['e']:>13}{a:11}{b:11}{(b/a-1)*100:7.2f}%{mx*100:9.1f}%  idx{mxi}")
    print('\nPOUL 26/11 =', h2['s']['POUL']['c'][len(h2['s']['POUL']['c'])-len(new_days)-1],
          '| last =', h2['s']['POUL']['c'][-1], 'on', h2['s']['POUL']['e'])


if __name__ == '__main__':
    main()
