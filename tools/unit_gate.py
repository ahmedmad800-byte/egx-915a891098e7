"""نقطة تحويل واحدة للوحدة + حارس مقداري دائم.

قاعدة 9 ديسمبر 2026:
- الوحدة والعملة تتسجل عند السحب لكل ملف على حدة.
- التحويل لمليون بيتم في الدالة دي بس، ومفيش تحويل صامت في أي مكان تاني.
- أي صف بوحدة مختلفة أو غير مسجّلة بيترفض، مش يتحوّل بصمت.
- الحارس المقداري (100 ضعف من وسيط السهم) بيتشغّل مع كل دفعة.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
UNITS = {'EGP': 1.0, 'EGP_thousand': 1_000.0, 'EGP_million': 1_000_000.0}

class UnitRejected(Exception):
    pass

def to_millions(value, unit, currency='EGP'):
    """التحويل الوحيد المسموح. وحدة غير معروفة = رفض، مش افتراض."""
    if unit not in UNITS:
        raise UnitRejected('وحدة غير معروفة: %r — الصف بيترفض' % (unit,))
    if currency != 'EGP':
        raise UnitRejected('عملة غير مدعومة: %r' % (currency,))
    return value * UNITS[unit] / 1_000_000.0

def magnitude_guard(rows, factor=100):
    """حارس دائم: صف إيراده بعيد عن وسيط سهمه بأكتر من factor ضعف = كسر وحدة محتمل."""
    by = collections.defaultdict(list)
    for r in rows:
        if r.get('revenue') is not None:
            by[r['ticker']].append(r['revenue'])
    med = {t: sorted(v)[len(v) // 2] for t, v in by.items() if v}
    bad = []
    for r in rows:
        m, v = med.get(r['ticker']), r.get('revenue')
        if m and v is not None and (v > m * factor or v < m / factor):
            bad.append(r)
    return bad

def load_rows():
    Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
    out = []
    for t, o in Q.items():
        for p in o.get('periods') or []:
            if p.get('months') != 3:
                continue
            v = ((p.get('key_items') or {}).get('revenue') or {}).get('value')
            out.append({'ticker': t, 'period_end': p['period_end'], 'revenue': v,
                        'unit': p.get('unit'), 'currency': p.get('currency')})
    return out

if __name__ == '__main__':
    rows = load_rows()
    bad = magnitude_guard(rows)
    c = collections.Counter(r['unit'] for r in rows)
    print('rows', len(rows), '· units', dict(c))
    print('magnitude guard (>100x off the ticker median):', len(bad), bad[:3])
    log = {'at': '2026-12-09', 'rows': len(rows), 'units': dict(c),
           'magnitude_violations': len(bad),
           'rule': 'الوحدة تتسجل عند السحب لكل ملف؛ التحويل في to_millions فقط؛ وحدة غير معروفة = رفض.'}
    json.dump(log, open(os.path.join(BASE, 'unit_log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
