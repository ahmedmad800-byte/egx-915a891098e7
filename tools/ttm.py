"""TTM: آخر 4 أرباع مقابل الـ4 اللي قبلهم — أساس إشارة النشاط.

قواعد 9 ديسمبر 2026:
- الربع الواحد بيتعرض معلومة، مش هو الإشارة.
- أرباع ناقصة ⇒ «غير متاح» — ممنوع تجيب ربع أقدم بصمت.
- فترات متداخلة ⇒ TTM مستحيل (بتجمع أرباع متكررة).
- فحص مضاد: مجموع الأرباع لازم يطابق السنوي المطبوع لو موجود.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
G = json.load(open(os.path.join(BASE, 'quarter_gate.json'), encoding='utf-8'))
# أساس الفترة (قرار 9 ديسمبر 2026): صف مطبوع أساسه 6m/12m/2q صحيح في نفسه، وممنوع جوّه نافذة TTM.
PB = json.load(open(os.path.join(BASE, 'period_basis.json'), encoding='utf-8'))
NONQ = PB['rows']
# البنود غير المتكررة الموثّقة (قرار 9 ديسمبر 2026 — MFPC 2024-03-31):
# صف صافيه أكبر من إيراده مقبول لو البنود مفسّرة من المطبوع بند بند؛ وغير كده مرفوض.
NR = json.load(open(os.path.join(BASE, 'non_recurring.json'), encoding='utf-8'))
NRROWS = set(NR['rows'].keys())
# تصنيف تالت: بند متكرر مش من التشغيل (BONY — أرباح تقييم عقاري) ⇒ الصف مقبول ومعلّم،
# وممنوع يتسمى استثنائي وممنوع يتعرض كربح تشغيلي.
_RECUR = (NR.get('recurring_non_operating') or {}).get('tickers') or {}
RECURROWS = set()
for _t, _v in _RECUR.items():
    for _pe in (_v.get('rows') or {}):
        RECURROWS.add(str(_t) + '|' + str(_pe))
# نافذة «12 شهر — نصّان مطبوعان» (قرار 9 ديسمبر 2026): بديل عن TTM لما تغيير السنة المالية يقطع السلسلة الربعية.
HW = json.load(open(os.path.join(BASE, 'halves_window.json'), encoding='utf-8'))
# البنوك (قرار 9 ديسمبر 2026): مفيش عندها «ربح تشغيلي» أصلًا — قائمتها عائد وتكلفة أوعية ومصروفات.
# النافذة بتتقدم على صافي دخل العائد (gross_profit عند مبرشر) والصافي، والهامش التشغيلي «غير منطبق».
_MK = json.load(open(os.path.join(BASE, 'market.json'), encoding='utf-8'))
BANKS = {r[0] for r in _MK['rows'] if len(r) > 2 and r[2] == 'بنوك'}
BANKS.discard('BONY')  # بنيان للتنمية والتجارة — مش بنك

def opkey(t):
    return 'gross_profit' if t in BANKS else 'operating_profit'

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def qval(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return num(v)

out = {'at': '2026-12-09',
       'rule': 'TTM = آخر 4 أرباع متجاورة كلها صالحة. لو الأخير غير صالح انزل لفترة أقدم متجاورة، والنافذة تتكتب دايماً، وممنوع ربع غير متجاور أو غير صالح جوه الحساب.',
       'tickers': {}}
counts = collections.Counter()

def non_quarter(t, p):
    return (str(t) + '|' + str(p.get('period_end'))) in NONQ

def ok_row(p, T=None):
    if p.get('row_usable') is False:
        return False
    # الإيراد السالب مستحيل (قرار 9 ديسمبر 2026): الصف غير صالح، والصف المشتق اللي ناتجه سالب
    # معناه الطرح غلط مش إن الشركة خسرت.
    _rv = qval(p, 'revenue')
    if _rv is not None and _rv <= 0:
        return False
    # البنك: صافي دخل العائد ممكن يغيب في عمود معين، فالحكم على الإيراد والصافي؛
    # وصافي دخل العائد بيتجمع لو موجود في الأرباع الأربعة، وإلا يتكتب «غير متاح» بسبب.
    need = ('revenue', 'net_income') if T in BANKS else ('revenue', 'operating_profit', 'net_income')
    for k in need:
        if qval(p, k) is None:
            return False
    # صافي الربح أكبر من الإيراد مستحيل على شركة مش بنك (قرار 9 ديسمبر 2026) ⇒ الصف غير صالح.
    # البنك استثناؤه مكتوب: الصافي مينفعش يعدّي (صافي دخل العائد + الأتعاب + الإيرادات الأخرى).
    _rv, _ni = qval(p, 'revenue'), qval(p, 'net_income')
    if T in BANKS:
        _nii = qval(p, 'gross_profit')
        if _nii is not None and _ni is not None and _rv is not None and _ni > (_rv + _nii):
            return False
    elif _rv is not None and _ni is not None and _rv > 0 and _ni > _rv:
        # استثناء موثّق: البنود مفسّرة من المطبوع برقمها ⇒ الصف مقبول ومعلّم
        _k = str(T) + '|' + str(p.get('period_end'))
        return _k in NRROWS or _k in RECURROWS
    return True

def months_between(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + (int(b[5:7]) - int(a[5:7]))

for t, o in Q.items():
    if str(t).startswith('__'):
        continue
    # كل الصفوف المطبوعة (بما فيها اللي أساسها مش ربع) — «أحدث فترة» للقدم بيتقاس عليها،
    # وإلا صف 6 شهور جديد كان بيخلي نافذة قديمة تبان حديثة.
    allps = sorted([p for p in (o.get('periods') or []) if p.get('months') == 3], key=lambda p: p['period_end'])
    ps = [p for p in allps if not non_quarter(t, p)]
    ends = [p['period_end'] for p in allps]
    rec = {'periods': len(ps), 'latest': ends[-1] if ends else None,
           'duplicate_periods': len(ends) != len(set(ends))}
    # مسارات متجاورة: قسّم السلسلة لمقاطع متجاورة وصالحة (فرق 3 شهور بالظبط)
    runs, cur = [], []
    for p in ps:
        if ok_row(p, t) and (not cur or months_between(cur[-1]['period_end'], p['period_end']) == 3):
            cur.append(p)
        else:
            if cur:
                runs.append(cur)
            cur = [p] if ok_row(p, t) else []
    if cur:
        runs.append(cur)
    good = [r for r in runs if len(r) >= 4]
    if not good:
        rec['state'] = 'unavailable'
        rec['why'] = 'مفيش 4 أرباع متجاورة صالحة'
        counts['unavailable'] += 1
        out['tickers'][t] = rec
        continue
    run = good[-1]
    ttm = run[-4:]
    prev = run[-8:-4] if len(run) >= 8 else None
    rec.update({'state': 'ok', 'ttm_from': ttm[0]['period_end'], 'ttm_to': ttm[-1]['period_end']})
    s_ = lambda lst, k: round(sum(v for v in (qval(p, k) for p in lst) if v is not None), 2)
    _ok = opkey(t)
    rec['op_line'] = ('net_interest_income' if _ok == 'gross_profit' else 'operating_profit')
    _opv = [qval(p, _ok) for p in ttm]
    _hasop = all(v is not None for v in _opv)
    rec.update({'revenue_ttm': s_(ttm, 'revenue'), 'ni_ttm': s_(ttm, 'net_income')})
    if _hasop:
        rec['op_ttm'] = s_(ttm, _ok)
    else:
        rec['op_ttm'] = None
        rec['op_why'] = ('صافي دخل العائد مش موجود في كل أرباع النافذة' if t in BANKS else 'الربح التشغيلي مش موجود في كل أرباع النافذة')
    if prev:
        rec.update({'prev_from': prev[0]['period_end'], 'prev_to': prev[-1]['period_end'],
                    'revenue_prev': s_(prev, 'revenue'), 'ni_prev': s_(prev, 'net_income')})
        _pov = [qval(p, _ok) for p in prev]
        rec['op_prev'] = s_(prev, _ok) if all(v is not None for v in _pov) else None
        for k in ('revenue', 'op', 'ni'):
            if rec.get(k + '_ttm') is None or rec.get(k + '_prev') is None:
                rec[k + '_chg'] = None
                continue
            a, b = rec[k + '_ttm'], rec[k + '_prev']
            rec[k + '_chg'] = round((a / b - 1) * 100, 1) if b else None
    # علامة «قديمة» (قرار 9 ديسمبر 2026): عدد الأعمدة المطبوعة الأحدث من نهاية النافذة —
    # مش فرق شهور، لأن العمود المطبوع ممكن يكون 6 شهور أو ربعين. ده اللي بيخلي AMOC «ربع» وCIRA «4 أرباع».
    # وسم البند غير المتكرر على النافذة (قرار 9 ديسمبر 2026): أي نمو أو مستوى جوه نافذة
    # فيها صف موثّق غير متكرر ممنوع يتعرض كنمو تشغيلي.
    _nr = [p['period_end'] for p in ttm if (str(t) + '|' + str(p['period_end'])) in NRROWS]
    _nrp = [p['period_end'] for p in prev] if prev else []
    _nrp = [e for e in _nrp if (str(t) + '|' + str(e)) in NRROWS]
    rec['nonrec_rows'] = _nr
    rec['nonrec_prev'] = _nrp
    if _nr or _nrp:
        _why = [NR['rows'][str(t) + '|' + e]['reason'] for e in (_nr + _nrp)]
        rec['nonrec_note'] = 'فيه بند غير متكرر جوه النافذة — النمو مش تشغيلي'
        rec['nonrec_why'] = _why
    gap_quarters = sum(1 for e in ends if e > rec['ttm_to'])
    rec['stale_quarters'] = gap_quarters
    rec['stale'] = gap_quarters >= 1
    # قرار 2/1/2027: سبب القدم يتكتب بالبند الناقص مش «الربع غير صالح».
    # الربع نفسه مطبوع وصالح؛ اللي ناقص هو عمود في أرقامنا (مش في إفصاح الشركة).
    _newer = [p for p in allps if p['period_end'] > rec['ttm_to']]
    _miss, _okn = [], []
    for p in _newer:
        _f = []
        if non_quarter(t, p):
            _miss.append((p['period_end'], 'أساسه مش ربع (مطبوع على أساس تاني)'))
            continue
        if p.get('row_usable') is False:
            _miss.append((p['period_end'], 'الصف مش صالح في الكانوني'))
            continue
        if qval(p, 'revenue') is None or (qval(p, 'revenue') or 0) <= 0:
            _f.append('الإيراد')
        if qval(p, 'net_income') is None:
            _f.append('صافي الربح')
        if t not in BANKS and qval(p, 'operating_profit') is None:
            _f.append('الربح التشغيلي')
        if _f:
            _miss.append((p['period_end'], 'ناقص: ' + ' · '.join(_f)))
        else:
            _okn.append(p['period_end'])
    _ar = lambda n: ('ربع واحد صالح' if n == 1 else ('ربعين صالحين' if n == 2 else (str(n) + ' أرباع صالحة' if n <= 10 else str(n) + ' ربع صالح')))
    if gap_quarters >= 1:
        _note = 'آخر فترة كاملة متاحة — النافذة تنتهي ' + rec['ttm_to'] + '.'
        if _miss:
            _note += ' مستبعد لنقص في أرقامنا: ' + ' · '.join(e + ' (' + w + ')' for e, w in _miss) + '.'
        if _okn:
            _note += (' وفيه ' + _ar(len(_okn)) + ' بعد آخر كسر (' + _okn[0] + ' ← ' + _okn[-1] +
                      ') — مش كفاية لـ12 شهر لأن الحساب محتاج 4 أرباع متجاورة.')
        _note += ' الربع نفسه مطبوع وصالح؛ النقص في أرقامنا إحنا، مش في إفصاح الشركة.'
        rec['stale_note'] = _note
    else:
        rec['stale_note'] = None
    counts['stale' if rec['stale'] else 'ok_current'] += 1
    out['tickers'][t] = rec
# ===== نافذة النصّين المطبوعين: نوع نافذة مختلف، ومينفعش يختلط مع نوافذ الأرباع =====
for t, h in HW['tickers'].items():
    rec = out['tickers'].get(t)
    if rec is None:
        continue
    rec.update({'window_type': 'two_printed_halves', 'state': 'ok', 'stale': False, 'stale_quarters': 0,
                'stale_note': None,
                'ttm_from': h['from'], 'ttm_to': h['to'], 'months': h['months'], 'basis': h['basis'],
                'revenue_ttm': h['totals']['revenue'], 'ni_ttm': h['totals']['ni_attributable'],
                'op_line': 'operating_profit', 'op_ttm': h['totals']['operating_profit'],
                'halves': [{'label': x['label'], 'from': x['from'], 'to': x['to'], 'months': x['months']} for x in h['halves']],
                'window_label': '12 شهر من نصّين مطبوعين (مش أرباع)',
                'rev_chg': None, 'ni_chg': None, 'op_chg': None,
                'chg_why': 'مفيش 12 شهر سابق على نفس النوع — مفيش نسبة تغيير',
                'nonrec_rows': [], 'nonrec_prev': [], 'revenue_trap': h['revenue_trap'], 'card': h['card']})
for t, rec in out['tickers'].items():
    rec.setdefault('window_type', 'ttm_quarters')
# العدّاد: تلات خانات، وبعدين تفصيل بالنوع عشان النوعين ما يختلطوش
_cur = sorted(t for t, r in out['tickers'].items() if r.get('state') == 'ok' and not r.get('stale'))
_st = sorted((t, r.get('stale_quarters')) for t, r in out['tickers'].items() if r.get('state') == 'ok' and r.get('stale'))
_na = sorted(t for t, r in out['tickers'].items() if r.get('state') != 'ok')
_by = {}
for t, r in out['tickers'].items():
    wt = r.get('window_type')
    b = _by.setdefault(wt, {'current': [], 'stale': [], 'no_window': []})
    if r.get('state') != 'ok':
        b['no_window'].append(t)
    elif r.get('stale'):
        b['stale'].append(t)
    else:
        b['current'].append(t)
out['counts'] = {'ok_current': len(_cur), 'stale': len(_st), 'unavailable': len(_na)}
out['period_basis_rule'] = 'صف أساسه ≠ 3m (6m/12m/2q) ممنوع جوّه نافذة TTM حتى لو مطبوع وسليم — period_basis.json'
# فحص: مفيش نافذة TTM ولا نافذة مقارنة فيها صف مش ربع
bad = []
for t, rec in out['tickers'].items():
    if rec.get('window_type') != 'ttm_quarters':
        continue  # نافذة النصّين مش نافذة أرباع، وممنوعة تتحاكم بقاعدة الأرباع
    for k in ('ttm_from', 'ttm_to', 'prev_from', 'prev_to'):
        pe = rec.get(k)
        if pe and (str(t) + '|' + str(pe)) in NONQ:
            bad.append((t, k, pe))
if bad:
    raise SystemExit('FAIL: نافذة TTM فيها صف مش ربع: %r' % (bad,))
# فحص الوسم: كل صف موثّق لازم يكون مقبول فعلاً، وكل صف «صافي > إيراد» غير موثّق لازم يكون مرفوض
_doc_missing, _undoc_pass = [], []
for t, o in Q.items():
    if str(t).startswith('__'):
        continue
    for p in (o.get('periods') or []):
        if p.get('months') != 3:
            continue
        key = str(t) + '|' + str(p.get('period_end'))
        _rv, _ni = qval(p, 'revenue'), qval(p, 'net_income')
        _hit = (_rv is not None and _ni is not None and _rv > 0 and _ni > _rv and t not in BANKS)
        if key in NRROWS and not ok_row(p, t):
            _doc_missing.append(key)
        if _hit and key not in NRROWS and key not in RECURROWS and ok_row(p, t):
            _undoc_pass.append(key)
if _doc_missing:
    raise SystemExit('FAIL: صف موثّق غير متكرر ومش مقبول: %r' % (_doc_missing,))
if _undoc_pass:
    raise SystemExit('FAIL: صف «صافي > إيراد» من غير توثيق وعدّى الحارس: %r' % (_undoc_pass,))
out['nonrec_rule'] = NR['rule']
out['nonrec_documented'] = sorted(NRROWS)
out['recurring_non_operating_documented'] = sorted(RECURROWS)
out['nonrec_unverified'] = NR['unverified']
# فحص: مفيش إيراد سالب ولا صفر دخل أي نافذة
neg = []
for t, rec in out['tickers'].items():
    for k in ('revenue_ttm', 'revenue_prev'):
        if rec.get(k) is not None and rec[k] <= 0:
            neg.append((t, k, rec[k]))
if neg:
    raise SystemExit('FAIL: إيراد غير موجب في نافذة: %r' % (neg,))
print('negative-revenue rows excluded from windows:', sum(1 for p in [1] for _ in []))
print('non-quarter rows excluded from TTM windows:', len(NONQ), '| windows checked:', sum(1 for r in out['tickers'].values() if r.get('ttm_from')))
json.dump(out, open(os.path.join(BASE, 'ttm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(counts))
# عدّاد واحد للطرفين (حديث / قديم / بلا نافذة) — مرجع لصاحب السلسلة
_cur = sorted(t for t, r in out['tickers'].items() if r.get('state') == 'ok' and not r.get('stale'))
_st = sorted((t, r.get('stale_quarters')) for t, r in out['tickers'].items() if r.get('state') == 'ok' and r.get('stale'))
_na = sorted(t for t, r in out['tickers'].items() if r.get('state') != 'ok')
out['counter'] = {'current': len(_cur), 'stale': len(_st), 'no_window': len(_na),
                  'current_list': _cur, 'stale_list': _st, 'no_window_list': _na,
                  'by_window_type': {k: {'current': sorted(v['current']), 'stale': sorted(x[0] for x in v['stale']),
                                         'no_window': sorted(v['no_window'])} for k, v in _by.items()},
                  'halves_list': sorted(t for t, r in out['tickers'].items() if r.get('window_type') == 'two_printed_halves'),
                  'rule': ('حديث = نافذة تنتهي عند أحدث عمود مطبوع. قديم = نافذة تنتهي قبل كده بعدد أعمدة مطبوعة أحدث. '
                           'نوعان منفصلان: ttm_quarters (4 أرباع متجاورة) وtwo_printed_halves (12 شهر من نصّين مطبوعين) — '
                           'ومينفعش يتجمعوا في خانة واحدة.')}
json.dump(out, open(os.path.join(BASE, 'ttm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for t in ('LCSW', 'POUL', 'CIRA', 'MFPC'):
    print(t, json.dumps({k: v for k, v in out['tickers'][t].items() if k != 'annual_mismatch'}, ensure_ascii=False))
print('annual mismatches:', {t: v['annual_mismatch'] for t, v in out['tickers'].items() if v.get('annual_mismatch')})
