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
ALLOW={('POUL','2026-09-27'):'اندماج: k=3.673145 (مؤقت 10/12/2026) — 1×3.673145×9.53 = 35.01 مقابل 38.23 = -8.4%، تغيّر قيمة حقيقي مش انقسام؛ المعامل القديم 2.6882413586 ملغي',
       ('ADIB','2025-11-10'):'يوم استحقاق اكتتاب 1:4 بسعر 10.10؛ الجلسة فتحت على سعر مرجعي 23.08 وفضلت بين 22.67 و23.34 (مش بيع) — k = 26.50 ÷ 23.08',
       ('EFIH','2025-05-26'):'معامل 1.5 مؤكد (0.5 سهم مجاني لكل سهم، قرار لجنة القيد 15/05/2025)؛ المصدر بدّل الأساس 26/05 قبل المرجعي 02/06 فالفرق 0.69% هو حركة السوق قبل البدل'}
bad=0
for e in sorted(D['ce'],key=lambda x:(x['t'],x['d'])):
    t,d=e['t'],e['d']
    if d not in D['dates']: print(f'FAIL {t} {d}: التاريخ مش موجود في dates'); bad+=1; continue
    C=D['px'][t]['c']; k=D['dates'].index(d)
    prev=next((C[j] for j in range(k-1,-1,-1) if C[j] and C[j]>0),None)
    cur=C[k]
    if not (prev and cur): print(f'SKIP {t} {d}: سعر ناقص قبل أو بعد ({prev} / {cur})'); continue
    if abs(prev/cur-1)<0.02:
        print(f'FAIL {t} {d}: السلسلة متصلة عبر الحدث ({prev}->{cur}) — المصدر معدّله بأثر رجعي، فالمعامل هنا تعديل مزدوج'); bad+=1; continue
    if e.get('k'):
        r=prev/cur; gap=abs(r/e['k']-1)*100
        ok=gap<=0.5; allow=ALLOW.get((t,d))
        tag='PASS' if ok else ('ALLOW' if allow else 'FAIL')
        print(f'{tag} {t} {d} k={e["k"]} raw {prev}/{cur}={r:.4f} gap={gap:.2f}%'+(f' — {allow}' if (allow and not ok) else ''))
        if not ok and not allow: bad+=1
    else:
        cpn=e.get('cpn') or 0
        print(f'INFO {t} {d} cpn={cpn} raw {prev}->{cur} ({100*(cur/prev-1):+.2f}%) — تعديل الكوبون من ce')
# فحص المنح: فجوة ≤ −40% في السلسلة من غير حدث في ce معناها إن المصدر ماعدّلش، فلازم معامل.
# والعكس: منحة عدّلها المصدر مالهاش فجوة، فتسجيلها كمعامل = تعديل مزدوج.
ced={(e['t'],e['d']) for e in D['ce']}
for t,X in D['px'].items():
    C=X['c']
    for k in range(1,len(C)):
        if not (C[k-1] and C[k]): continue
        mv=C[k]/C[k-1]-1
        if mv<=-0.40:
            covered=any((t,dd) in ced for dd in (D['dates'][k-1],D['dates'][k]))
            print(f"{'INFO' if covered else 'FAIL'} {t} {D['dates'][k]} فجوة {mv*100:.2f}% "+('ومغطاة بحدث ce' if covered else 'من غير حدث ce — المصدر ماعدّلش، لازم معامل'))
            if not covered: bad+=1
# فحص تكرار: نفس (السهم، التاريخ) في ce وفي pxadj داخل index.html = تعديل مزدوج
import re as _re
hp=os.path.join(os.path.dirname(os.path.abspath(p)),'index.html')
if os.path.exists(hp):
    H=open(hp,encoding='utf-8').read()
    for m in _re.finditer(r"pxadj\.push\(\{t:'([A-Z0-9]+)',d:'([0-9-]{10})'",H):
        if (m.group(1),m.group(2)) in ced:
            guarded='D.ce.some(' in H[max(0,m.start()-140):m.start()]
            print(f"{'INFO' if guarded else 'FAIL'} {m.group(1)} {m.group(2)}: موجود في ce وفي pxadj مع بعض"+(' — محمي بشرط ce.some' if guarded else ' — تعديل مزدوج')); bad+=0 if guarded else 1
# فحص نسبة الملكية: أي حدث في ce ليه pre_shares و post_shares و holder_pct، النسبة الضمنية
# (pre_shares × k ÷ post_shares) لازم تطابق النسبة المعلنة في حدود التقريب. الفحص ده عام على السجل كله.
PCT_TOL=0.001
for e in D['ce']:
    if not all(x in e for x in ('pre_shares','post_shares','holder_pct')): continue
    if not e.get('k'):
        print(f"FAIL {e['t']} {e['d']}: pre_shares/post_shares/holder_pct موجودين من غير معامل k"); bad+=1; continue
    imp=e['pre_shares']*e['k']/e['post_shares']; dif=abs(imp-e['holder_pct'])
    tag='PASS' if dif<=PCT_TOL else 'FAIL'
    print(f"{tag} {e['t']} {e['d']} نسبة الملكية الضمنية {imp*100:.4f}% مقابل المعلنة {e['holder_pct']*100:.4f}% (فرق {dif*100:.3f} نقطة مئوية)")
    if dif>PCT_TOL: bad+=1
# فحص حقول التصنيف: ca_type و comparatives_restated لازم موجودين وقيمهم من القوائم المسموحة
TYPES={'cash_dividend','stock_dividend_bonus','rights_issue','share_exchange_merger','capital_change'}
REST={'yes','no','not_applicable','unknown'}
for e in D['ce']:
    if e.get('ca_type') not in TYPES: print(f"FAIL {e['t']} {e['d']}: ca_type مش معروف ({e.get('ca_type')})"); bad+=1
    if e.get('comparatives_restated') not in REST: print(f"FAIL {e['t']} {e['d']}: comparatives_restated مش معروف ({e.get('comparatives_restated')})"); bad+=1
    if e.get('ca_type')=='cash_dividend' and e.get('comparatives_restated')!='not_applicable':
        print(f"FAIL {e['t']} {e['d']}: كوبون نقدي لازم comparatives_restated = not_applicable"); bad+=1
    if e.get('ca_type')=='share_exchange_merger' and e.get('comparatives_restated')=='not_applicable':
        print(f"FAIL {e['t']} {e['d']}: اندماج مينفعش not_applicable — عدد الأسهم بيتعدّل بأثر رجعي"); bad+=1
WEIGHT={'yes','no'}
for e in D['ce']:
    if e.get('weighting_effect') not in WEIGHT: print(f"FAIL {e['t']} {e['d']}: weighting_effect مش معروف ({e.get('weighting_effect')})"); bad+=1
    if e.get('ca_type')=='cash_dividend' and e.get('weighting_effect')!='no':
        print(f"FAIL {e['t']} {e['d']}: كوبون نقدي مابيغيّرش عدد الأسهم — weighting_effect لازم no"); bad+=1
    if e.get('ca_type') in ('rights_issue','share_exchange_merger') and e.get('weighting_effect')!='yes':
        print(f"FAIL {e['t']} {e['d']}: {e.get('ca_type')} بيغيّر عدد الأسهم خلال الفترة — weighting_effect لازم yes"); bad+=1
print('FAILS:',bad)
sys.exit(1 if bad else 0)
