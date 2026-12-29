#!/usr/bin/env python3
"""بيتا البنوك من weekly_closes.csv — الطريقة الوحيدة المعتمدة.

الطريقة (كلها معلنة هنا ومطبقة في الكود):
- نوع العائد: بسيط (P_t / P_{t-1} − 1) — مش لوغاريتمي.
- التعديل: مفيش تعديل توزيعات ولا تجزئة — إغلاقات خام من ملف الأسعار (adjusted = false).
- محاذاة الأسابيع: مفتاح الأسبوع = ISO week (YYYY-Www) وبناخد آخر إغلاق في الأسبوع لكل سهم/مؤشر.
- الأسبوع المرجعي: أول أسبوع في الملف هو الأساس، والعائد بيبدأ من الأسبوع التاني.
- العائد الزائد: مش مستخدم — انحدار OLS على عائد المؤشر مباشرة.
- الأزواج: أي أسبوع ناقص في السهم أو المؤشر بيتشال هو والعائد اللي بعده.
- بيتا = cov(سهم, مؤشر) / var(مؤشر) على الأزواج المتاحة.
"""
import csv, io, sys

def load(path):
    rows = list(csv.DictReader(io.open(path, encoding='utf-8-sig')))
    out = {'weeks': [], 'ADIB': {}, 'SAUD': {}, 'FAIT': {}, 'EGX30': {}}
    for r in rows:
        w = r['week']
        out['weeks'].append(w)
        for k in ('ADIB', 'SAUD', 'FAIT', 'EGX30'):
            v = r.get(k, '')
            if v not in ('', None):
                out[k][w] = float(v)
    return out

def beta(d, tk):
    weeks = [w for w in d['weeks'] if w in d[tk] and w in d['EGX30']]
    rs, rm = [], []
    for i in range(1, len(weeks)):
        a, b = weeks[i - 1], weeks[i]
        rs.append(d[tk][b] / d[tk][a] - 1)
        rm.append(d['EGX30'][b] / d['EGX30'][a] - 1)
    n = len(rs)
    ma = sum(rs) / n; mb = sum(rm) / n
    cov = sum((rs[i] - ma) * (rm[i] - mb) for i in range(n))
    var = sum((rm[i] - mb) ** 2 for i in range(n))
    return {'beta': cov / var, 'n_returns': n, 'weeks_used': len(weeks),
            'first_week': weeks[0], 'last_week': weeks[-1]}

if __name__ == '__main__':
    d = load(sys.argv[1] if len(sys.argv) > 1 else 'weekly_closes.csv')
    res = {'weeks_in_file': len(d['weeks']), 'first': d['weeks'][0], 'last': d['weeks'][-1],
           'method': 'عائد بسيط · بلا تعديل توزيعات/تجزئة · ISO week · آخر إغلاق في الأسبوع · OLS على EGX30'}
    for tk in ('ADIB', 'SAUD', 'FAIT'):
        res[tk] = beta(d, tk)
    import json
    print(json.dumps(res, ensure_ascii=False, indent=1))
