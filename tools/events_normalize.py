#!/usr/bin/env python3
"""طبقة تطبيع تقويم الأحداث على المخطط الحقيقي للملف. مابتلمسش التطبيق.

حقول الملف: ticker,type,amount_per_share,currency,coupon_no,payments,instalment,payment_date,
entitlement_date,ex_date,ex_date_basis,record_date,release_date,meeting_date,listing_date,
effective_date,mirror_url,ratio,notes,status,date_confidence,source_url,source_name,id

مخرجات كل صف: amount_paid (من amount_per_share، مش مستخرج من نص)، amount_adjusted (يُحسب بمعامل
تعديل السلسلة عند تاريخ الاستحقاق)، ex_date (متحقق أو محسوب = الجلسة اللي بعد نهاية الحق)،
record_date تانوي، provenance، flags[].
"""
import json, sys, datetime

CASH = {'cash_dividend','cash_dividend_instalment'}
NEED_DATE = {'earnings_release':'release_date','ga':'meeting_date','ga_ordinary':'meeting_date',
             'ga_extraordinary':'meeting_date','cash_dividend':'ex_date','cash_dividend_instalment':'ex_date',
             'bonus_shares':'ex_date','employee_stock_options':'effective_date'}

def is_session(d): return d.weekday() in (6,0,1,2,3)
def next_session(d):
    n=d+datetime.timedelta(days=1)
    while not is_session(n): n+=datetime.timedelta(days=1)
    return n
def pd_(s):
    if not s: return None
    try: return datetime.date.fromisoformat(str(s)[:10])
    except Exception: return None

def load_corrections(p):
    try: return json.load(open(p,encoding='utf-8'))
    except Exception: return {}

def normalize(rows, corr, adj=None):
    adj = adj or {}
    excluded = {(c['ticker'], c.get('date')) for c in corr.get('excluded',[])}
    pending = {c['ticker'] for c in corr.get('pending',[])}
    corr_rows = {(c['ticker'],c['type']): c for c in corr.get('corrections',[])}
    app_rec = set(corr.get('provenance_app_record',{}).get('tickers',[]))
    out=[]
    for r in rows:
        f=[]; o=dict(r)
        tk,ty=r['ticker'],r['type']
        _c=corr_rows.get((tk,ty)) or (corr_rows.get((tk,'cash_dividend')) if ty=='cash_dividend_instalment' else None)
        if _c:
            for kk in ('entitlement_date','ex_date','payment_date','meeting_date','amount_per_share'):
                if _c.get(kk) not in (None,''): o[kk]=_c[kk]
            if _c.get('instalments'): o['payments']=_c['instalments']
        # exclusions / pending
        for (xt,xd) in excluded:
            if tk==xt and (not xd or str(r.get('ex_date') or r.get('entitlement_date') or '')[:10]==xd):
                o['flags']=['مستبعد: '+next((c['reason'] for c in corr['excluded'] if c['ticker']==tk),'')]
                o['provenance']='excluded'; out.append(o); continue
        # required date
        k=NEED_DATE.get(ty)
        if k and not o.get(k): f.append('تاريخ ناقص (%s)'%k)
        # ex from entitlement
        ent,ex=pd_(o.get('entitlement_date')),pd_(o.get('ex_date'))
        if ent and not ex:
            o['ex_date']=next_session(ent).isoformat(); f.append('ex محسوب من نهاية الحق')
        elif ent and ex:
            want=next_session(ent)
            if ex!=want: f.append('فرق جلسة — عطلة رسمية محتملة')
        # نهاية الحق = الجلسة قبل الـex لو مش موجودة (قرار 9 ديسمبر)
        if ex and not ent:
            prev=ex-datetime.timedelta(days=1)
            while not is_session(prev): prev-=datetime.timedelta(days=1)
            o['entitlement_date']=prev.isoformat(); f.append('نهاية حق محسوبة = الجلسة قبل الـex')
        if ent and not is_session(ent): f.append('نهاية الحق مش جلسة')
        # amounts
        ap=o.get('amount_per_share')
        if ty in CASH:
            o['amount_paid']=ap
            if ap in (None,''): f.append('مبلغ ناقص')
            elif tk in adj: o['amount_adjusted']=round(float(ap)*adj[tk],6)
            else: o['amount_adjusted']=None; f.append('معامل التعديل مش متاح — adjusted لسه محسوبش')
        else:
            o['amount_paid']=None; o['amount_adjusted']=None
        # provenance
        dc=o.get('date_confidence')
        prov = 'disclosure' if dc=='confirmed' else ('computed' if dc in ('derived_from_text','computed') else 'tentative')
        if tk in app_rec: prov='app_record'; f.append('مصدر أضعف: من سجل التطبيق مش من إفصاح')
        if tk in pending: prov='pending'; f.append('معلّق')
        c=corr_rows.get((tk,ty))
        if c:
            prov='correction'; f.append('مصحّح بقرار 9 ديسمبر')
            for kk in ('entitlement_date','ex_date','payment_date','meeting_date'):
                if c.get(kk): o[kk]=c[kk]
            if c.get('instalments'): o['payments']=c['instalments']
            if c.get('pending'): o['provenance']='pending'; f.append('معلّق')
        o['provenance']=prov; o['flags']=f
        out.append(o)
    return out

def report(norm):
    cash=[r for r in norm if r['type'] in CASH]
    return {
        'rows':len(norm),
        'rows_missing_required_date':[ (r['ticker'],r['type']) for r in norm if any(x.startswith('تاريخ ناقص') for x in r['flags'])],
        'cash_rows':len(cash),
        'cash_missing_amount':[r['ticker'] for r in cash if r['amount_paid'] in (None,'')],
        'cash_missing_entitlement':[r['ticker'] for r in cash if not r.get('entitlement_date')],
        'cash_missing_payment':[r['ticker'] for r in cash if not r.get('payment_date')],
        'ex_derived':[r['ticker'] for r in norm if 'ex محسوب من نهاية الحق' in r['flags']],
        'session_gap':[r['ticker'] for r in norm if 'فرق جلسة' in ' '.join(r['flags'])],
        'excluded':[r['ticker'] for r in norm if r['provenance']=='excluded'],
        'pending':[r['ticker'] for r in norm if r['provenance']=='pending'],
        'app_record':[r['ticker'] for r in norm if 'مصدر أضعف' in ' '.join(r['flags'])],
        'provenance':{k:sum(1 for r in norm if r['provenance']==k) for k in ('disclosure','computed','tentative','app_record','correction','pending','excluded')},
    }

if __name__=='__main__':
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    rows=d['events'] if isinstance(d,dict) and 'events' in d else d
    corr=load_corrections('tools/events_corrections.json')
    norm=normalize(rows,corr)
    rep=report(norm)
    print(json.dumps(rep,ensure_ascii=False,indent=1))
    if len(sys.argv)>2:
        json.dump({'rows':norm,'report':rep},open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
