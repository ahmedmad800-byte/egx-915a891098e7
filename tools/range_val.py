#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تقييم المدى: نطاق قيمة عادلة من مضاعفين — مضاعف السهم نفسه على النافذة المتاحة، ووسيط القطاع من الـ32 سهم.
مصادر: quarterly_all.json (ربحية السهم لكل فترة) + سلاسل الأسعار اللي التطبيق بيشتغل عليها + market.json (القطاعات).
مفيش مصدر خارجي مدفوع. الوسيط بيتحسب من أسهم القطاع اللي عندنا بس.
"""
import json, statistics, sys, datetime, io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
LAG_DAYS = 45           # تقدير: الفترة بتتاح للسوق بعد 45 يوم من نهاية الفترة
PCTS = (20, 50, 80)     # عتبات المضاعف جوه النافذة
MIN_SECTOR = 4          # أقل عدد أسهم لوسيط قطاع

def d(s): return datetime.date.fromisoformat(s)

def quarters(entry):
    """ربحية السهم لكل ربع من القيم التراكمية المنشورة."""
    out = []
    for p in entry.get('periods', []):
        eps = (p.get('key_items') or {}).get('eps') or {}
        cum = eps.get('cumulative_to_period')
        pe = p.get('period_end')
        if cum is None or not pe:
            continue
        out.append({'end': pe, 'months': p.get('months'), 'cum': cum,
                    'status': p.get('status'), 'fy': p.get('fiscal_year')})
    out.sort(key=lambda x: x['end'])
    q = []
    for r in out:
        m = r['months']
        if m not in (3, 6, 9, 12):
            continue
        prev = [x for x in q if x['fy'] == r['fy'] and x['end'] < r['end']]
        base = max(prev, key=lambda x: x['end'])['cum'] if prev else 0.0
        val = r['cum'] - base
        q.append({'end': r['end'], 'eps': val, 'cum': r['cum'], 'fy': r['fy'], 'months': m})
    return q

def ttm_at(q, day):
    """مجموع أرباع آخر 12 شهر المتاحة قبل يوم معين (مع تأخير الإفصاح)."""
    cut = (d(day) - datetime.timedelta(days=LAG_DAYS)).isoformat()
    have = [x for x in q if x['end'] <= cut]
    if len(have) < 4:
        return None
    last4 = have[-4:]
    return sum(x['eps'] for x in last4)

def pct(vals, p):
    if not vals: return None
    v = sorted(vals)
    if len(v) == 1: return v[0]
    k = (len(v) - 1) * p / 100.0
    lo = int(k); hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)

def main():
    hist = json.load(io.open('/tmp/hist_all.json', encoding='utf-8'))['t']
    raw = json.load(io.open(os.path.join(PD, 'raw_closes.json'), encoding='utf-8'))['s']
    qa = json.load(io.open(os.path.join(PD, 'quarterly_all.json'), encoding='utf-8'))
    mkt = json.load(io.open(os.path.join(PD, 'market.json'), encoding='utf-8'))
    sec_of = {r[0]: r[2] for r in mkt['rows'] if isinstance(r, list) and len(r) > 2}

    rows = {}
    for tk, h in hist.items():
        q = quarters(qa.get(tk, {}))
        series = [tuple(x) for x in raw.get(tk) or []]
        if not series:
            series = [tuple(x) for x in h['c']]
        if h.get('px') and h.get('last') and (not series or series[-1][0] < h['last']):
            series = series + [(h['last'], h['px'])]
        pe_hist = []
        for day, px in series:
            e = ttm_at(q, day)
            if e and e > 0 and px > 0:
                pe_hist.append(px / e)
        eps_now = ttm_at(q, series[-1][0]) if series else None
        px_now = h.get('px')
        pe_now = (px_now / eps_now) if (eps_now and eps_now > 0 and px_now) else None
        band = {('p%d' % p): pct(pe_hist, p) for p in PCTS}
        rows[tk] = {
            'tk': tk, 'sector': h.get('sec') or sec_of.get(tk), 'px': px_now,
            'eps_ttm': None if eps_now is None else round(eps_now, 3),
            'pe_now': None if pe_now is None else round(pe_now, 2),
            'n_sessions': len(series), 'first': series[0][0] if series else None, 'last': series[-1][0] if series else None,
            'n_pe': len(pe_hist), 'band': {k: (None if v is None else round(v, 2)) for k, v in band.items()},
            'quarters': len(q),
        }

    # وسيط القطاع من الـ32
    by_sec = {}
    for tk, r in rows.items():
        if r['pe_now'] and r['pe_now'] > 0 and r['sector']:
            by_sec.setdefault(r['sector'], []).append(r['pe_now'])
    sec_tab = {}
    for s, pes in by_sec.items():
        sec_tab[s] = {'n': len(pes), 'median_pe': round(statistics.median(pes), 2),
                      'members': sorted(t for t, r in rows.items() if r['sector'] == s and r['pe_now']),
                      'usable': len(pes) >= MIN_SECTOR}

    for tk, r in rows.items():
        sec = sec_tab.get(r['sector'] or '')
        r['sector_n'] = sec['n'] if sec else 0
        r['sector_median_pe'] = sec['median_pe'] if sec else None
        r['sector_usable'] = bool(sec and sec['usable'])
        eps = r['eps_ttm']
        b = r['band']
        own = None
        if eps and eps > 0 and b['p20'] and b['p80']:
            own = {'low': round(b['p20'] * eps, 2), 'mid': round(b['p50'] * eps, 2), 'high': round(b['p80'] * eps, 2)}
        r['own'] = own
        secv = None
        if eps and eps > 0 and r['sector_usable'] and r['sector_median_pe']:
            v = round(r['sector_median_pe'] * eps, 2)
            secv = {'v': v, 'pe': r['sector_median_pe'], 'n': r['sector_n']}
        r['sector_val'] = secv
        if own and secv:
            r['range'] = {'low': min(own['low'], secv['v']), 'high': max(own['high'], secv['v']), 'methods': 2}
            r['tag'] = 'مضاعفين'
        elif own:
            r['range'] = {'low': own['low'], 'high': own['high'], 'methods': 1}
            r['tag'] = 'طريقة واحدة'
        else:
            r['range'] = None
            r['tag'] = 'مفيش نطاق'
        r['cap'] = 'مراجعة' if (r['tag'] != 'مضاعفين') else 'عادي'

    out = {
        'generated': datetime.date.today().isoformat(),
        'window': {'type': 'النافذة المتاحة', 'label': 'النافذة: سنتين مش 5',
                   'why': 'سلاسل الأسعار المتاحة 435 جلسة لكل سهم (من 2025-02-19)، مش 5 سنين. مضاعف الـ5 سنين محتاج سحب تاريخ أطول.',
                   'n_sessions': 435},
        'method': {'disclosure_lag_days': LAG_DAYS, 'percentiles': list(PCTS),
                   'sector_rule': 'وسيط القطاع من الـ32 سهم، والقاعدة %d أسهم أو أكتر. أقل من كده مفيش مضاعف قطاع.' % MIN_SECTOR,
                   'naming': 'وسيط القطاع من الـ32 سهم — مش مضاعف قطاع رسمي',
                   'eps': 'ربحية السهم لكل ربع من الفروق التراكمية المنشورة، وTTM = آخر 4 أرباع متاحة قبل التاريخ'},
        'sector_table': sec_tab,
        'rows': [rows[t] for t in sorted(rows)],
    }
    with io.open(os.path.join(PD, 'range_val.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('sectors', len(sec_tab), 'usable', sum(1 for v in sec_tab.values() if v['usable']))
    print('two methods', sum(1 for r in rows.values() if r['tag'] == 'مضاعفين'),
          'one method', sum(1 for r in rows.values() if r['tag'] == 'طريقة واحدة'),
          'none', sum(1 for r in rows.values() if r['tag'] == 'مفيش نطاق'))
    for t in ('ADIB', 'POUL', 'CLHO', 'PHDC', 'SAUD'):
        r = rows[t]
        print(t, 'eps', r['eps_ttm'], 'pe', r['pe_now'], 'band', r['band'], 'own', r['own'], 'sec', r['sector_median_pe'], r['sector_n'], 'range', r['range'], r['tag'])

if __name__ == '__main__':
    main()
