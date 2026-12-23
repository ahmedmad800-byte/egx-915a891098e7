#!/usr/bin/env python3
"""فحص اتساق معاملات ce مع السلسلة المخزّنة. يتشغل مع كل تحديث لبيانات الأسعار.
الاستخدام: python3 ce_check.py [مسار data.js]  (الافتراضي ../../data.js)
كل حدث k: نسبة السعر الخام قبل/بعد التاريخ لازم تساوي معامل ce (فرق <= 0.5%).
أي سهم يفشل يطلع في التقرير — الفشل معناه إما معامل غلط أو تغيّر قيمة حقيقي (اندماج) لازم يتسجل في ALLOW.
"""
import json,sys,os
p=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(__file__),'..','..','data.js')
s=open(p,encoding='utf-8').read(); i=s.index('const EGXD=')+len('const EGXD=')
D,_=json.JSONDecoder().raw_decode(s[i:])
# تغيّرات قيمة حقيقية مؤكدة من الإفصاح — مش أخطاء معامل
ALLOW={('POUL','2026-09-27'):'اندماج: صاحب السهم القديم خسر 33% (1×2.688×9.53 مقابل 38.20) — تغيّر قيمة حقيقي مش انقسام',
       ('ADIB','2025-11-10'):'يوم استحقاق اكتتاب 1:4 بسعر 10.10؛ الجلسة فتحت على سعر مرجعي 23.08 وفضلت بين 22.67 و23.34 (مش بيع) — k = 26.50 ÷ 23.08',
       ('EFIH','2025-05-26'):'معامل 1.5 مؤكد (0.5 سهم مجاني لكل سهم، قرار لجنة القيد 15/05/2025)؛ المصدر بدّل الأساس 26/05 قبل المرجعي 02/06 فالفرق 0.69% هو حركة السوق قبل البدل'}
# أحداث لأسهم خارج الـ32 (مفيش سلسلة سعرية في التطبيق) — entry مرجعي مش تعديل، مفيش سعر نقارن بيه
REF={('DEIN','2026-12-14'):'حق اكتتاب 4 جديد لكل 11 أصلي بسعر 4.00 ج، نهاية حق 13/12/2026؛ DEIN مش من الـ32 فمفيش سلسلة تتعدل — المعامل يتحدد من إقفال 13/12'}
bad=0
for e in sorted(D['ce'],key=lambda x:(x['t'],x['d'])):
    t,d=e['t'],e['d']
    if t not in D['px']:
        if (t,d) in REF: print(f'REF {t} {d}: {REF[(t,d)]}')
        else: print(f'FAIL {t} {d}: السهم مش في السلسلة ومش مسجل في REF'); bad+=1
        continue
    if d not in D['dates']:
        if d > D['dates'][-1]:
            print(f'PENDING {t} {d}: الحدث مجدول بعد آخر جلسة مسجلة ({D["dates"][-1]}) — يتفحص تلقائياً بعد ما الجلسة تنسجل')
            continue
        print(f'FAIL {t} {d}: التاريخ مش موجود في dates'); bad+=1; continue
    C=D['px'][t]['c']; k=D['dates'].index(d)
    prev=next((C[j] for j in range(k-1,-1,-1) if C[j] and C[j]>0),None)
    cur=C[k]
    if not (prev and cur): print(f'SKIP {t} {d}: سعر ناقص قبل أو بعد ({prev} / {cur})'); continue
    if e.get('k'):
        r=prev/cur; gap=abs(r/e['k']-1)*100
        ok=gap<=0.5; allow=ALLOW.get((t,d))
        tag='PASS' if ok else ('ALLOW' if allow else 'FAIL')
        print(f'{tag} {t} {d} k={e["k"]} raw {prev}/{cur}={r:.4f} gap={gap:.2f}%'+(f' — {allow}' if (allow and not ok) else ''))
        if not ok and not allow: bad+=1
    else:
        cpn=e.get('cpn') or 0
        print(f'INFO {t} {d} cpn={cpn} raw {prev}->{cur} ({100*(cur/prev-1):+.2f}%) — تعديل الكوبون من ce')
print('FAILS:',bad)
sys.exit(1 if bad else 0)
