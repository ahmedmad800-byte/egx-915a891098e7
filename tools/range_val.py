#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تقييم المدى: نطاق قيمة عادلة من مضاعفين — مضاعف السهم نفسه على النافذة، ووسيط القطاع من الـ32 سهم.

مصادر: hist_mubasher.json (إغلاقات يومية من مباشر، سحب بتاريخه) + quarterly_all.json (ربحية السهم لكل فترة)
+ market.json (القطاعات) + prices.json (آخر إغلاق مسجل).
مفيش مصدر خارجي مدفوع. الوسيط بيتحسب من أسهم القطاع اللي عندنا بس.

النافذة: 5 سنين حقيقية لو السلسلة بتغطيها، وإلا أطول فترة متاحة، والكارت بيسمّيها بالسنة وعدد الجلسات لكل سهم.
"""
import json, statistics, datetime, io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
LAG_DAYS = 45           # تقدير: الفترة بتتاح للسوق بعد 45 يوم من نهاية الفترة
PCTS = (20, 50, 80)
MIN_SECTOR = 4
MAIN_YEARS = 5.0        # النافذة الأساسية
CMP_YEARS = 2.0         # نافذة المقارنة
WIDTH_MAX = 1.5         # قاعدة التباعد
SECTOR_MAX_RATIO = 1.5  # استبعاد وسيط القطاع لو بعيد أكتر من كده

def d(s): return datetime.date.fromisoformat(s)

def quarters(entry):
    out = []
    for p in entry.get('periods', []):
        eps = (p.get('key_items') or {}).get('eps') or {}
        cum = eps.get('cumulative_to_period'); pe = p.get('period_end')
        if cum is None or not pe: continue
        out.append({'end': pe, 'months': p.get('months'), 'cum': cum, 'fy': p.get('fiscal_year')})
    out.sort(key=lambda x: x['end'])
    q = []
    for r in out:
        if r['months'] not in (3, 6, 9, 12): continue
        prev = [x for x in q if x['fy'] == r['fy'] and x['end'] < r['end']]
        base = max(prev, key=lambda x: x['end'])['cum'] if prev else 0.0
        q.append({'end': r['end'], 'eps': r['cum'] - base, 'cum': r['cum'], 'fy': r['fy'], 'months': r['months']})
    return q

def ttm_at(q, day):
    cut = (d(day) - datetime.timedelta(days=LAG_DAYS)).isoformat()
    have = [x for x in q if x['end'] <= cut]
    if len(have) < 4: return None
    return sum(x['eps'] for x in have[-4:])

def pct(vals, p):
    if not vals: return None
    v = sorted(vals)
    if len(v) == 1: return v[0]
    k = (len(v) - 1) * p / 100.0
    lo = int(k); hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)

def band(series, q, years, last_day):
    cut = (d(last_day) - datetime.timedelta(days=int(round(365.25 * years)))).isoformat()
    w = [x for x in series if x[0] >= cut]
    pes = []
    for day, px in w:
        e = ttm_at(q, day)
        if e and e > 0 and px and px > 0:
            pes.append(px / e)
    if len(pes) < 60: return None
    b = {('p%d' % p): pct(pes, p) for p in PCTS}
    return {'n_sessions': len(w), 'first': w[0][0], 'last': w[-1][0],
            'years': round((d(w[-1][0]) - d(w[0][0])).days / 365.25, 2),
            'n_pe': len(pes), 'band': {k: round(v, 2) for k, v in b.items()}}

def main():
    hist = json.load(io.open(os.path.join(PD, 'hist_mubasher.json'), encoding='utf-8'))['s']
    qa = json.load(io.open(os.path.join(PD, 'quarterly_all.json'), encoding='utf-8'))
    mkt = json.load(io.open(os.path.join(PD, 'market.json'), encoding='utf-8'))
    pj = json.load(io.open(os.path.join(PD, 'prices.json'), encoding='utf-8'))
    plast = sorted((pj.get('days') or {}).keys())[-1]
    pcls = (pj['days'][plast] or {}).get('s') or {}
    sec_of = {r[0]: r[2] for r in mkt['rows'] if isinstance(r, list) and len(r) > 2}

    rows = {}
    for tk, raw in hist.items():
        q = quarters(qa.get(tk, {}))
        series = [(r[0], r[4]) for r in raw if r[4] and r[4] > 0]
        live = (pcls.get(tk) or {}).get('c')
        if live: series = [x for x in series if x[0] < plast] + [(plast, live)]
        if not series: continue
        last_day = series[-1][0]
        b5 = band(series, q, MAIN_YEARS, last_day)
        b2 = band(series, q, CMP_YEARS, last_day)
        eps_now = ttm_at(q, last_day)
        px_now = series[-1][1]
        r = {'tk': tk, 'sector': sec_of.get(tk), 'px': px_now,
             'eps_ttm': None if eps_now is None else round(eps_now, 3),
             'pe_now': None if not (eps_now and eps_now > 0) else round(px_now / eps_now, 2),
             'w5': b5, 'w2': b2}
        for tag, bb in (('5y', b5), ('2y', b2)):
            own = None
            if bb and eps_now and eps_now > 0:
                own = {'low': round(bb['band']['p20'] * eps_now, 2), 'mid': round(bb['band']['p50'] * eps_now, 2),
                       'high': round(bb['band']['p80'] * eps_now, 2)}
            r['own_' + tag] = own
        rows[tk] = r

    by_sec = {}
    for tk, r in rows.items():
        if r['pe_now'] and r['pe_now'] > 0 and r['sector']:
            by_sec.setdefault(r['sector'], []).append(r['pe_now'])
    sec_tab = {s: {'n': len(v), 'median_pe': round(statistics.median(v), 2), 'usable': len(v) >= MIN_SECTOR,
                   'members': sorted(t for t, rr in rows.items() if rr['sector'] == s and rr['pe_now'])}
               for s, v in by_sec.items()}

    for tk, r in rows.items():
        sec = sec_tab.get(r['sector'] or '')
        r['sector_n'] = sec['n'] if sec else 0
        r['sector_usable'] = bool(sec and sec['usable'])
        eps = r['eps_ttm']
        for tag in ('5y', '2y'):
            own = r['own_' + tag]
            secv = None; exc = None
            if eps and eps > 0 and r['sector_usable'] and sec:
                v = round(sec['median_pe'] * eps, 2)
                if own and own['high'] > 0 and v > SECTOR_MAX_RATIO * own['high']:
                    exc = {'v': v, 'ratio': round(v / own['high'], 2), 'n': sec['n'], 'pe': sec['median_pe']}
                else:
                    secv = {'v': v, 'pe': sec['median_pe'], 'n': sec['n']}
            r['sector_' + tag] = secv
            r['sector_excluded_' + tag] = exc
            if own and secv:
                rng = {'low': min(own['low'], secv['v']), 'high': max(own['high'], secv['v']), 'methods': 2}
                tagv = 'مضاعفين'
            elif own:
                rng = {'low': own['low'], 'high': own['high'], 'methods': 1}
                tagv = 'طريقة واحدة'
            else:
                rng = None; tagv = 'مفيش نطاق'
            r['range_' + tag] = rng
            if rng:
                w = round(rng['high'] / rng['low'], 2) if rng['low'] else None
                rel = bool(w and w <= WIDTH_MAX)
                r['width_' + tag] = w; r['reliable_' + tag] = rel
                r['tag_' + tag] = 'غير موثوق' if not rel else tagv
            else:
                r['width_' + tag] = None; r['reliable_' + tag] = False; r['tag_' + tag] = tagv
            r['cap_' + tag] = 'مراجعة' if r['tag_' + tag] != 'مضاعفين' else 'عادي'

    out = {
        'generated': datetime.date.today().isoformat(),
        'window': {'main_years': MAIN_YEARS, 'cmp_years': CMP_YEARS,
                   'label_rule': 'الكارت بيسمّي النافذة لكل سهم بالسنة وعدد الجلسات من hist_mubasher.json',
                   'source': 'Mubasher chartData — سحب بتاريخه في hist_mubasher.json'},
        'method': {'disclosure_lag_days': LAG_DAYS, 'percentiles': list(PCTS),
                   'sector_rule': 'وسيط القطاع من الـ32 سهم، والحد %d أسهم' % MIN_SECTOR,
                   'naming': 'وسيط القطاع من الـ32 سهم — مش مضاعف قطاع رسمي',
                   'spread_rule': 'العرض فوق %s مرة = غير موثوق = السقف مراجعة مش بيع' % WIDTH_MAX,
                   'sector_exclude_rule': 'وسيط القطاع بيتستبعد لو جا فوق %s مرة أعلى مضاعف السهم' % SECTOR_MAX_RATIO,
                   'eps': 'ربحية السهم TTM من الفروق التراكمية المنشورة، آخر 4 أرباع متاحة قبل التاريخ',
                   'price_rule': 'السعر الحالي = آخر إغلاق مسجل في prices.json'},
        'sector_table': sec_tab,
        'rows': [rows[t] for t in sorted(rows)],
    }
    json.dump(out, io.open(os.path.join(PD, 'range_val.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    rel5 = [t for t, r in rows.items() if r['reliable_5y']]
    rel2 = [t for t, r in rows.items() if r['reliable_2y']]
    print('names', len(rows), 'last close', plast)
    print('reliable 5y:', len(rel5), sorted(rel5))
    print('reliable 2y:', len(rel2), sorted(rel2))
    for tag in ('5y', '2y'):
        print(tag, {k: sum(1 for r in rows.values() if r['tag_' + tag] == k) for k in ('مضاعفين', 'طريقة واحدة', 'غير موثوق', 'مفيش نطاق')})
    for t in ('ADIB', 'POUL', 'CLHO', 'PHDC', 'SAUD', 'BONY', 'VLMRA'):
        r = rows[t]
        print(t, 'px', r['px'], 'eps', r['eps_ttm'],
              '| 5y', (r['w5'] or {}).get('n_sessions'), (r['w5'] or {}).get('first'), '->', (r['w5'] or {}).get('last'),
              'band', (r['w5'] or {}).get('band'), 'range', r['range_5y'], 'w', r['width_5y'], r['tag_5y'],
              '| 2y range', r['range_2y'], 'w', r['width_2y'], r['tag_2y'])

if __name__ == '__main__':
    main()
