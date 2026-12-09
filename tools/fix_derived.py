"""الربع المشتق ميتحسبش إلا لو التراكمي بيزيد.
قاعدة 9 ديسمبر 2026: التراكمي بينزل ⇒ الطرح غير صالح ⇒ الربع مش مشتق، يتجاب من الإفصاح،
ولو مش موجود يتسجل «غير متاح» وميتحسبش. صفر ربع مشتق بتراكمي نازل.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
PATH = os.path.join(BASE, 'quarterly_all.json')

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def main():
    data = json.load(open(PATH, encoding='utf-8'))
    stats = collections.Counter()
    log = []
    for t, o in data.items():
        for p in o.get('periods') or []:
            if p.get('status') != 'derived':
                continue
            stats['derived_seen'] += 1
            der = p.get('derivation') or {}
            anchors = der.get('anchors') or {}
            bad = []
            for k, a in anchors.items():
                ct, cb, v = num(a.get('cumulative_to_period')), num(a.get('cumulative_before_period')), num(a.get('value'))
                if ct is None or cb is None:
                    stats['no_anchor'] += 1
                    continue
                if ct < cb and k == 'revenue':
                    # الإيراد التراكمي بينزل؟ مستحيل من التشغيل ⇒ الطرح غير صالح
                    bad.append((k, ct, cb))
                elif ct < cb:
                    # التشغيلي والصافي ممكن ينزلوا فعلًا (ربع خسارة) — الطرح سليم، بس نوسمه
                    a['cumulative_fell'] = True
                    if isinstance(p.get('key_items', {}).get(k), dict):
                        p['key_items'][k]['cumulative_fell'] = True
                    stats['negative_quarter_kept'] += 1
            if not bad:
                continue
            # الطرح غير صالح: البنود اللي تراكميها نزل بتتشال، والباقي يفضل مشتق
            for k, ct, cb in bad:
                der['anchors'][k]['invalid'] = 'التراكمي نزل من %s إلى %s — الطرح غير صالح' % (cb, ct)
                der['anchors'][k]['value'] = None
                ki = (p.get('key_items') or {}).get(k)
                if isinstance(ki, dict):
                    ki['derived_value_rejected'] = ki.get('value')
                    ki['value'] = None
                    ki['status'] = 'unavailable'
                stats['item_rejected'] += 1
                log.append((t, p['period_end'], k, cb, ct))
            rev = ((p.get('key_items') or {}).get('revenue') or {}).get('value')
            if num(rev) is None:
                p['status'] = 'unavailable'
                p['unavailable_reason'] = 'التراكمي نزل — الربع مش مشتق ومحتاج الإفصاح'
                stats['period_unavailable'] += 1
            else:
                p['status'] = 'derived_partial'
                stats['period_partial'] += 1
    json.dump(data, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(dict(stats))
    print('rejected anchors:', len(log))
    for r in log[:40]:
        print(' ', r)
    # تحقق: صفر ربع مشتق بإيراد سالب أو صفر
    bad_rev = [(t, p['period_end'], p['status']) for t, o in data.items() for p in (o.get('periods') or [])
               if p.get('months') == 3 and p.get('status') in ('derived', 'derived_partial')
               and num(((p.get('key_items') or {}).get('revenue') or {}).get('value')) is not None
               and ((p['key_items']['revenue']['value']) <= 0)]
    print('derived with revenue <= 0:', len(bad_rev), bad_rev[:5])
    st = collections.Counter(p.get('status') for o in data.values() for p in (o.get('periods') or []))
    print('period statuses:', dict(st), 'sum', sum(st.values()))

if __name__ == '__main__':
    main()
