#!/usr/bin/env python3
"""يبني op_gate.json من الكانوني (quarterly_all.json). الملف ده بيقراه التطبيق (window.OPGATE).

ليه الملف ده موجود: كان مفيش سكريبت مولّده، ففضل على v3 بعد ما v4 اتعمد، والتطبيق كان بيعرض
الربح التشغيلي القديم 293.63 بدل المطبوع 317.12. المولّد ده بيمنع تكرار ده.

القاعدة المكتوبة — كلها من الكانوني، مفيش رقم بيتكتب بالإيد:

1) الصفوف المرشحة: صف `row_usable = yes` وفيه `operating_profit`. الصف غير الصالح أو الناقص
   التشغيلي ميدخلش، لأن قاعدة الكانوني إنه ميدخلش أي حساب.
2) `latest` = أحدث صف مرشح. `quarters` = كل الصفوف المرشحة من الأحدث للأقدم.
3) `nine_m_<سنة>` = مجموع التشغيلي لـ3 أرباع تنتهي في نفس الشهر/اليوم بتاع `latest` أو قبله
   في السنة دي. أقل من 3 أرباع ⇒ null مع عدد الأرباع المتاحة (مفيش تخمين ولا تعويض).
4) `op_label` من الملف القديم (وسم مش رقم). `months` = «3 أشهر».
5) `rev`: إيراد الكانوني. الأسهم اللي كل صفوفها القديمة كانت `rev = null` (مالهاش بند إيراد
   في البوابة) تفضل `null` — القايمة دي محسوبة من الملف القديم نفسه، مش مكتوبة بالإيد.
6) `pdf` = رابط الإفصاح في الكانوني.
7) كل `null` بيطلع معاه سببه في البيانات نفسها (مش في الكود): `nine_m_<سنة>_why` نص عربي،
   و`excluded_latest` = الصفوف الأحدث اللي اتشالت وليه. خانة فاضية من غير سبب بتتقري «مفيش بيانات»،
   والحقيقة إن البيانات موجودة والصف مش صالح.

الاستخدام:
  python3 tools/op_gate.py --check   # يقارن، مبيكتبش
  python3 tools/op_gate.py --write   # يكتب op_gate.json
"""
import json, os, sys, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
OLD_PATH = os.path.join(BASE, 'op_gate.json')
OLD = {x['ticker']: x for x in json.load(open(OLD_PATH, encoding='utf-8'))}

MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
QL = {3: '1Q', 6: '2Q', 9: '3Q', 12: '4Q'}


def end_fmt(pe):
    y, m, d = pe.split('-')
    return '%s-%s-%s' % (d, MON[int(m) - 1], y)


def rev_null_by_design():
    """الأسهم اللي كل صفوفها القديمة rev = null: مالهاش بند إيراد في البوابة."""
    out = set()
    for tk, o in OLD.items():
        qs = o.get('quarters') or []
        if qs and all(q.get('rev') is None for q in qs):
            out.add(tk)
    return out


def build():
    no_rev = rev_null_by_design()
    built = {}
    for tk, o in Q.items():
        if tk == '__meta__':
            continue
        allp = sorted(o.get('periods') or [], key=lambda p: p['period_end'], reverse=True)
        ps = [p for p in allp if p.get('row_usable') and (p.get('key_items') or {}).get('operating_profit')]
        if not ps:
            continue
        label = (OLD.get(tk) or {}).get('op_label', 'الدخل من العمليات التشغيلية')

        def rec(p):
            k = p['key_items']
            return {'end': end_fmt(p['period_end']),
                    'qlabel': p.get('quarter_label_mubasher') or QL[int(p['period_end'][5:7])],
                    'months': '3 أشهر', 'op_label': label,
                    'op': k['operating_profit']['value'],
                    'ni': (k.get('net_income') or {}).get('value'),
                    'rev': None if tk in no_rev else (k.get('revenue') or {}).get('value'),
                    'pdf': p.get('disclosure_pdf'), '_pe': p['period_end']}

        qs = [rec(p) for p in ps]
        latest = qs[0]
        ly, md = int(latest['_pe'][:4]), latest['_pe'][5:]

        def nine(y):
            sel = [r for r in qs if r['_pe'][:4] == str(y) and r['_pe'][5:] <= md][:3]
            return (round(sum(r['op'] for r in sel), 2) if len(sel) == 3 else None), len(sel)

        n26, c26 = nine(ly)
        n25, c25 = nine(ly - 1)

        def why(y, c):
            if c == 3:
                return None
            have = [r for r in qs if r['_pe'][:4] == str(y) and r['_pe'][5:] <= md]
            return ('فيه أقل من 3 أرباع صالحة في السنة دي (%d من 3)' % c) if have or c else 'مفيش ولا ربع صالح في السنة دي'

        # الصفوف الأحدث من latest اللي اتشالت: السبب لازم يبان على الشاشة
        excl = []
        for p2 in allp:
            if p2['period_end'] <= latest['_pe']:
                break
            k = p2.get('key_items') or {}
            if not p2.get('row_usable'):
                rs = p2.get('row_state') or ''
                pb = p2.get('period_basis') or ''
                if pb in ('six_months', 'nine_months'):
                    rsn = 'أساس الفترة %s مش ربع' % pb
                else:
                    rsn = 'الصف غير صالح (%s)' % (rs or 'بدون حالة')
            elif not k.get('operating_profit'):
                rsn = 'الربح التشغيلي مش مقروء من المصدر'
            else:
                continue
            excl.append({'end': end_fmt(p2['period_end']), 'reason': rsn,
                         'row_state': p2.get('row_state'), 'period_basis': p2.get('period_basis')})
        built[tk] = {'ticker': tk, 'status': 'ok', 'op_label': label,
                     'nine_m_2025': n25, 'nine_m_2025_quarters': c25, 'nine_m_2025_why': why(ly - 1, c25),
                     'nine_m_2026': n26, 'nine_m_2026_quarters': c26, 'nine_m_2026_why': why(ly, c26),
                     'excluded_latest': excl,
                     'latest': {k: v for k, v in latest.items() if k != '_pe'},
                     'quarters': [{k: v for k, v in r.items() if k != '_pe'} for r in qs]}
    return built


def compare(built):
    """أي حقل في الملف القديم مش زي الجديد: يتطبع بالسبب، ميتكتبش عليه."""
    diffs = []
    for tk in sorted(built):
        o = OLD.get(tk)
        if not o:
            diffs.append((tk, 'مش موجود في القديم', None, None))
            continue
        b = built[tk]
        for f in ('nine_m_2025', 'nine_m_2026', 'nine_m_2025_quarters', 'nine_m_2026_quarters'):
            if o.get(f) != b.get(f):
                diffs.append((tk, f, o.get(f), b.get(f)))
        if o['latest']['end'] != b['latest']['end']:
            diffs.append((tk, 'latest.end', o['latest']['end'], b['latest']['end']))
            continue
        for f in ('op', 'ni', 'rev'):
            if o['latest'].get(f) != b['latest'].get(f):
                diffs.append((tk, 'latest.' + f, o['latest'].get(f), b['latest'].get(f)))
    return diffs


if __name__ == '__main__':
    b = build()
    d = compare(b)
    print('أسهم:', len(b), '| حقول مختلفة:', len(d))
    for row in d:
        print('   %-6s %-22s قديم %-12s جديد %s' % row)
    if '--accept-canonical' in sys.argv:
        json.dump([b[t] for t in sorted(b)], open(OLD_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('اتكتب op_gate.json من الكانوني (الفرق فوق هو تصحيحات v4 + صفوف غير صالحة اتشالت)')
    elif '--write' in sys.argv:
        if len(d):
            print('\nمتكتبش: فيه حقول مختلفة محتاجة قرار. الملف زي ما هو.')
            sys.exit(1)
        json.dump([b[t] for t in sorted(b)], open(OLD_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('اتكتب op_gate.json')
