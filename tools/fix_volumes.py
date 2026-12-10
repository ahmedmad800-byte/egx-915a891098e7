#!/usr/bin/env python3
"""استبدال أحجام التداول المقرّبة/المعدّلة بالأرقام الفعلية (cashIn+cashOut).

الخلفية: حقل volume في Mubasher chartData معدّل بعامل الحدث الرأسمالي (منسوب
لأساس ما بعد الحدث)، بينما cashInVolume+cashOutVolume = الأسهم المتداولة فعلاً.
نفس المنطق اللي اتطبّق على POUL.

المدخل: ملف pairs فيه لكل سهم سلاسل "التاريخ:الأسهم_المتداولة" (ناتج jsjob).
المخرج: --apply يكتب prices.json + data.js، والافتراضي dry-run يطبع الجدول فقط.

تواريخ مشتركة بين الـ32 سهم فيها cashIn/cashOut بايظة (صفر أو ناقصة) وبتتستثنى:
2026-01-05, 2026-02-12, 2026-06-11, 2026-08-13, 2026-09-09, 2025-11-10, 2026-11-10
"""
import json, re, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626', 'prices.json')
DJ = os.path.join(ROOT, 'data.js')
BAD_DAYS = {'2026-01-05', '2026-02-12', '2026-06-11', '2026-08-13',
            '2026-09-09', '2025-11-10', '2026-11-10'}


def load_data_js(path):
    src = open(path, encoding='utf-8').read()
    i = src.index('const EGXD=')
    obj, end = json.JSONDecoder().raw_decode(src[i + len('const EGXD='):])
    return src, i + len('const EGXD='), end, obj


def main():
    pairs_path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/vol2_out.json'
    apply = '--apply' in sys.argv
    pairs = json.load(open(pairs_path))['result']
    src, start, end, d = load_data_js(DJ)
    dates = d['dates']
    pj = json.load(open(PJ, encoding='utf-8'))

    total = 0
    report = []
    for t, blob in sorted(pairs.items()):
        traded = {}
        for item in blob.split(','):
            if not item:
                continue
            day, val = item.split(':')
            if day in BAD_DAYS:
                continue
            traded[day] = int(float(val))
        n = 0
        samples = []
        v = d['px'][t]['v']
        for idx, day in enumerate(dates):
            if day in traded:
                old, new = v[idx], traded[day]
                if abs(old - new) > 1:
                    if len(samples) < 2:
                        samples.append((day, old, new))
                    v[idx] = new
                    n += 1
        for day, row in pj['days'].items():
            if day in traded and t in row['s']:
                old, new = row['s'][t]['v'], traded[day]
                if abs(old - new) > 1:
                    if len(samples) < 2:
                        samples.append((day, old, new))
                    row['s'][t]['v'] = new
                    n += 1
        total += n
        report.append((t, n, samples))

    print(f"{'t':6}{'cells':>7}  sample (date, stored -> traded)")
    for t, n, s in report:
        print(f"{t:6}{n:7}  " + ' · '.join(f"{a} {b:,} -> {c:,}" for a, b, c in s))
    print('TOTAL', total)

    if apply:
        body = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
        open(DJ, 'w', encoding='utf-8').write(src[:start] + body + src[start + end:])
        json.dump(pj, open(PJ, 'w', encoding='utf-8'), ensure_ascii=False,
                  separators=(',', ':'), sort_keys=True)
        print('WROTE data.js + prices.json')


if __name__ == '__main__':
    main()
