"""جرد الأعمدة: كم ربع مطبوع وكم مشتق لكل سهم، وإيه من طابور الإفصاح بيتحل بعمود مطبوع.

قاعدة 9 ديسمبر 2026: الأولوية لتغطية الأرباع المطبوعة، لأنها بتلغي التلوث من أصله
بدل ما يتصلّح ربع ربع.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
REQ = json.load(open(os.path.join(BASE, 'disclosure_requests.json'), encoding='utf-8'))

inv = {'at': '2026-12-09', 'rule': 'الربع المطبوع أولوية على أي مشتق — التغطية بتحل التلوث من أصله.', 'tickers': {}}
tot = collections.Counter()
for t, o in Q.items():
    ps = [p for p in (o.get('periods') or []) if p.get('months') == 3]
    c = collections.Counter(p.get('column_kind') for p in ps)
    inv['tickers'][t] = {'printed': c.get('three_months', 0), 'derived': c.get('cumulative', 0),
                         'standalone': c.get('standalone', 0), 'unknown': c.get('period_unknown', 0),
                         'total': len(ps), 'printed_periods': [p['period_end'] for p in ps if p.get('column_kind') == 'three_months']}
    tot.update(c)

want = collections.defaultdict(set)
for r in REQ['requests']:
    if r.get('period_end'):
        want[r['ticker']].add(r['period_end'])
covered = collections.defaultdict(list)
for t, periods in want.items():
    have = set(inv['tickers'].get(t, {}).get('printed_periods') or [])
    covered[t] = {'queue_periods': sorted(periods), 'already_printed': sorted(have & periods), 'needs_print': sorted(periods - have)}

inv['totals'] = dict(tot)
inv['queue_coverage'] = {t: {'needs_print': len(v['needs_print']), 'already_printed': len(v['already_printed'])} for t, v in covered.items()}
inv['queue_needs_print_total'] = sum(v['needs_print'] for v in inv['queue_coverage'].values())
inv['note'] = 'العدّ على مستوى (سهم، فترة) فريد — الطلبات المتكررة على نفس الفترة بتتعد مرة.'
json.dump(inv, open(os.path.join(BASE, 'column_inventory.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('totals', dict(tot))
print('queue items needing a printed column:', inv['queue_needs_print_total'], 'of', len([r for r in REQ['requests'] if r.get('period_end')]))
for t, v in sorted(inv['queue_coverage'].items(), key=lambda kv: -kv[1]['needs_print'])[:8]:
    print(' ', t, 'needs_print', v['needs_print'], 'already_printed', v['already_printed'])
