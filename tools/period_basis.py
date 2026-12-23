"""أساس الفترة على كل صف (قرار 9 ديسمبر 2026).

المشكلة اللي بتحلها الطبقة دي: الكانوني بيسجّل `months: 3` على كل صف لأنه مأخوذ من عرض
مبرشر الربعي، لكن فيه صفوف مطبوعة جوّاه أساسها مش ربع (6 شهور / 12 شهر / ربعين).
الصفوف دي **صحيحة في نفسها** (مطبوعة ومربوطة بحساب) — بس ممنوعة تدخل أي حساب ربعي أو نافذة TTM،
ومسموح بيها في قراءة السنة/التراكمي.

الكانوني `684347ac…` مقفول (قرار 9 ديسمبر): الطبقة دي ملف منفصل مربوط ببصمة الكانوني.
لو الكانوني اتغيّر، السكربت بيفشل بصوت عالي بدل ما يبني على بصمة قديمة.
"""
import csv, hashlib, json, os, sys

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
CANONICAL = os.path.join(BASE, 'quarterly_all.json')
OUT = os.path.join(BASE, 'period_basis.json')
CSV_PATH = '/downloads/quarterly_series_canonical_v29-e87b27d0-b52aaa93.csv'
EXPECTED_CSV_SHA = 'e87b27d0359744c52e81132dd6e8536b504a10cbe200f391f9a87c9f771679a8'

TOL = 0.02  # المطبوع مقرّب لخانة عشرية واحدة في بعض الصفوف

# الجدول اللي وصل من صاحب السلسلة (9 ديسمبر 2026). الأساس والاسم من عنده، والحساب بيتحقق هنا.
ROWS = [
    # tk, period_end, basis, label, span, proof parts
    ('AMOC', '2025-12-31', '6m',
     'الفترة الانتقالية (1 يوليو – 31 ديسمبر 2025)',
     ('2025-07-01', '2025-12-31'),
     {'kind': 'comparative_6m', 'ticker': 'AMOC', 'parts': ['2024-09-30', '2024-12-31'], 'stated': 18246.08}),
    ('ORAS', '2024-12-31', '6m', 'النصف الثاني 2024 (يوليو – ديسمبر 2024)', ('2024-07-01', '2024-12-31'),
     {'kind': 'residual', 'cum_to': 4732.30, 'cum_before': 1477.40, 'stated': 3254.90}),
    # BONY 2025-12-31 اتشال (قرار 10 ديسمبر 2026): على v7 الصف ربع عادي — 258.20 = 856.26 − 598.06،
    # وperiod_basis فاضي = الافتراضي «ربع من الفيد». الأرقام القديمة هنا (1235.54 / 379.27 / 856.27)
    # كانت من نسخة قديمة من الكانوني وبتتقال عنها الفترة الغلط.
    ('CPCI', '2023-03-31', '2q', 'ربعين (أكتوبر 2022 – مارس 2023)', ('2022-10-01', '2023-03-31'),
     {'kind': 'residual', 'cum_to': 917.65, 'cum_before': 252.10, 'stated': 665.55}),
    ('CPCI', '2024-03-31', '2q', 'ربعين (أكتوبر 2023 – مارس 2024)', ('2023-10-01', '2024-03-31'),
     {'kind': 'residual', 'cum_to': 1380.43, 'cum_before': 335.32, 'stated': 1045.11}),
    ('CPCI', '2025-06-30', '6m', 'النصف الأول 2025 (يناير – يونيو 2025)', ('2025-01-01', '2025-06-30'),
     {'kind': 'residual', 'cum_to': 3133.09, 'cum_before': 1053.75, 'stated': 2079.34}),
    ('MILS', '2026-03-31', '2q', 'ربعين (أكتوبر 2025 – مارس 2026)', ('2025-10-01', '2026-03-31'),
     {'kind': 'residual', 'cum_to': 1079.36, 'cum_before': 218.18, 'stated': 861.18}),
    # LCSW 2026-06-30 اتشال (قرار 10 ديسمبر 2026): v10 بيرجّعه ربع عادي — 2,433.07 + 1,956.80 = 4,389.87
    # = التراكمي المطبوع، وperiod_basis = quarter. الوسم القديم (نصف سنة) كان بيقفل الصف من الحساب الربعي.
    ('MPCI', '2026-06-30', '12m', 'اثنا عشر شهرًا (يوليو 2025 – يونيو 2026)', ('2025-07-01', '2026-06-30'),
     {'kind': 'fy_after_three_quarters', 'column': 1705.93, 'q': [497.89, 457.63],
      'half': [375.20, 375.20], 'stated': 750.41}),
]

MONTHS = {'3m': 3, '6m': 6, '12m': 12, '2q': 6}


def sha256_closed(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def close(a, b, tol=TOL):
    return abs(float(a) - float(b)) <= tol


def main():
    got = sha256_closed(CSV_PATH)
    if got != EXPECTED_CSV_SHA:
        sys.exit('FAIL: بصمة الكانوني اتغيّرت: %s (المتوقع %s)' % (got[:16], EXPECTED_CSV_SHA[:16]))
    canon = json.load(open(CANONICAL, encoding='utf-8'))
    meta_sha = (canon.get('__meta__') or {}).get('sha256')
    if meta_sha != EXPECTED_CSV_SHA:
        sys.exit('FAIL: __meta__.sha256 في الكانوني مختلف عن الملف: %s' % meta_sha)

    with open(CSV_PATH, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    idx = {(r['ticker'], r['period_end']): r for r in rows}
    by_tk = {}
    for r in rows:
        by_tk.setdefault(r['ticker'], {})[r['period_end']] = r

    out_rows, problems, proofs, warns = {}, [], [], []
    for tk, pe, basis, label, span, proof in ROWS:
        r = idx.get((tk, pe))
        if r is None:
            problems.append('%s %s: الصف مش موجود في الكانوني' % (tk, pe))
            continue
        if basis == '3m':
            problems.append('%s %s: أساس 3m مش المفروض يتسجل كاستثناء' % (tk, pe))
        months = MONTHS[basis]
        # 1) الحساب: الجزء المطبوع لازم يطابق الدليل
        calc = None
        if proof['kind'] == 'residual':
            calc = float(proof['cum_to']) - float(proof['cum_before'])
            if not close(calc, r['revenue_m']):
                problems.append('%s %s: %s − %s = %.2f مش %s' % (tk, pe, proof['cum_to'], proof['cum_before'], calc, r['revenue_m']))
            if not close(calc, proof['stated']):
                problems.append('%s %s: المحسوب %.2f مش المذكور %.2f' % (tk, pe, calc, proof['stated']))
        elif proof['kind'] == 'comparative_6m':
            parts = [by_tk[proof['ticker']].get(p) for p in proof['parts']]
            if any(p is None for p in parts):
                problems.append('%s %s: أرباع المقارن مش موجودة' % (tk, pe))
            else:
                calc = sum(float(p['revenue_m']) for p in parts)
                if not close(calc, proof['stated']):
                    problems.append('%s %s: المقارن المحسوب %.2f مش المذكور %.2f' % (tk, pe, calc, proof['stated']))
        elif proof['kind'] == 'twice_max_quarter':
            tk2 = proof['quarter_ticker']
            prev_rows = [r for (t2, pe2), r in idx.items() if t2 == tk2 and pe2 < proof['before'] and r['row_usable'] == 'yes']
            mx = max(float(r['revenue_m']) for r in prev_rows)
            calc = 2 * mx
            if not close(float(r['revenue_m']), proof['stated']):
                problems.append('%s %s: الإيراد %s مش %s' % (tk, pe, r['revenue_m'], proof['stated']))
            if float(proof['stated']) <= calc:
                problems.append('%s %s: الإيراد %.2f مش أكبر من ضعف أعلى ربع %.2f — مش دليل تراكمي' % (tk, pe, proof['stated'], calc))
            calc = round(calc, 2)
        elif proof['kind'] == 'sum_of_parts':
            calc = sum(proof['parts'])
            if not close(calc, proof['stated']):
                problems.append('%s %s: مجموع %s = %.3f مش المذكور %.2f' % (tk, pe, '+'.join(map(str, proof['parts'])), calc, proof['stated']))
        elif proof['kind'] == 'fy_after_three_quarters':
            calc = float(proof['column']) - sum(proof['q'])
            if not close(calc, proof['stated']):
                problems.append('%s %s: %.2f − %s = %.2f مش المذكور %.2f' % (tk, pe, proof['column'], '+'.join(map(str, proof['q'])), calc, proof['stated']))
            if not close(sum(proof['half']), calc):
                problems.append('%s %s: نصفين %s = %.2f مش %.2f' % (tk, pe, '+'.join(map(str, proof['half'])), sum(proof['half']), calc))
        proofs.append({'row': tk + ' ' + pe, 'computed': round(calc, 2) if calc is not None else None,
                       'stated': proof.get('stated')})

        # 2أ) قاعدة الوسم (درس 9 ديسمبر 2026 — وسم FAIT غلط): لو فيه صف ربع مجاور (قبل الصف بـ3 شهور)
        # ومجموعه مع الصف = التراكمي المطبوع، يبقى الاتنين أرباع والوسم غلط.
        _ct = r.get('revenue_cumulative_to')
        if _ct not in (None, '') and basis != '3m':
            prev_cands = sorted(k[1] for k in idx if k[0] == tk and k[1] < pe)
            prev_pe = prev_cands[-1] if prev_cands else None
            if prev_pe:
                _pm = (int(pe[:4]) - int(prev_pe[:4])) * 12 + (int(pe[5:7]) - int(prev_pe[5:7]))
                if _pm == 3:
                    _sum = float(idx[(tk, prev_pe)]['revenue_m']) + float(r['revenue_m'])
                    if close(_sum, float(_ct)):
                        problems.append('%s %s: وسم %s غلط — الصف %s + الربع المجاور %s = %.2f = التراكمي المطبوع ⇒ الاتنين أرباع'
                                        % (tk, pe, basis, r['revenue_m'], idx[(tk, prev_pe)]['revenue_m'], _sum))
        # 2ب) الصف ممنوع يكون ربع: لازم يكون خارج أي حساب ربعي في الكانوني نفسه
        if r['row_usable'] != 'no':
            warns.append('%s %s: أساس %s لكن row_usable=%s — حارس الكانوني مش شايفه' % (tk, pe, basis, r['row_usable']))
        if span:
            a, b = span
            span_months = (int(b[:4]) - int(a[:4])) * 12 + (int(b[5:7]) - int(a[5:7])) + 1
            if span_months != months:
                problems.append('%s %s: المدى %s→%s = %d شهر مش %d' % (tk, pe, a, b, span_months, months))
        _extra = proof.get('extra') or {}
        out_rows[tk + '|' + pe] = {
            'ticker': tk, 'period_end': pe, 'period_basis': basis, 'period_label': label,
            'months': months, 'span': list(span) if span else None,
            'usable_annual': True, 'usable_quarter': False, 'in_ttm_window': False,
            'proof': proof, 'proof_computed': round(calc, 2) if calc is not None else None,
            'canonical_row_usable': r['row_usable'],
            'canonical_note': (r['row_note'] or '')[:400],
            'source': 'دليل الفترات من صاحب السلسلة 2026-12-09 + تحقق حسابي من الكانوني',
        }
        out_rows[tk + '|' + pe].update(_extra)

    # 3) الجدول ده دليل من صاحب السلسلة، والكانوني بقى فيه عمود period_basis. لازم يتقاطعوا.
    #    اختلاف مش بيوقف البناء: الجدول مدعوم بحساب على أرقام الكانوني نفسه، والعمود ممكن يوصف
    #    العمود التراكمي مش الصف. بس بيتكتب في الملف ويتطبع، عشان حد يشوفه بدل ما حد يفترضه.
    CANON_MONTHS = {'quarter': 3, '': 3, 'six_months': 6, 'nine_months': 9, 'full_year': 12}
    conflicts = []
    for k, v in out_rows.items():
        r = idx.get((v['ticker'], v['period_end']))
        if r is None:
            continue
        cb = (r['period_basis'] or '')
        cm = CANON_MONTHS.get(cb)
        if cm is None:
            conflicts.append({'row': k, 'table': v['period_basis'], 'canonical': cb,
                              'why': 'قيمة أساس في الكانوني مش معروفة للحراس'})
        elif cm != v['months']:
            conflicts.append({'row': k, 'table': v['period_basis'], 'table_months': v['months'],
                              'canonical': cb, 'canonical_months': cm,
                              'arithmetic': ('الجدول' if v.get('proof_computed') is not None and
                                             r['revenue_m'] not in (None, '') and
                                             close(v['proof_computed'], float(r['revenue_m'])) else 'مش مثبت'),
                              'why': 'الجدول والعمود مختلفين على أساس الصف'})
    total = len(rows)
    non_q = len(out_rows)
    bases = {}
    for v in out_rows.values():
        bases[v['period_basis']] = bases.get(v['period_basis'], 0) + 1
    if non_q != len(ROWS):
        problems.append('عدد الصفوف المسجلة %d مش %d' % (non_q, len(ROWS)))

    doc = {
        'at': '2026-12-10',
        'canonical_sha256': EXPECTED_CSV_SHA,
        'canonical_rows': total,
        'rule': ('كل صف ليه أساس: 3m / 6m / 12m / 2q. الصف اللي أساسه ≠ 3m صحيح في نفسه ومطبوع، '
                 'ومسموح في قراءة السنة/التراكمي، وممنوع في أي حساب ربع أو نافذة TTM. '
                 'الاسم المعروض بييجي من period_label، مش من خانة مبرشر.'),
        'counts': {'rows_total': total, 'rows_3m_default': total - non_q, 'rows_non_quarter': non_q, 'by_basis': bases},
        'rows': out_rows,
        'proofs': proofs,
        'table_vs_canonical': conflicts,
    }
    for c in conflicts:
        print('CONFLICT:', c['row'], '— الجدول', c['table'], 'مقابل الكانوني', repr(c['canonical']),
              '· الحساب بيأيد:', c.get('arithmetic'), '·', c['why'])
    for w in warns:
        print('WARN:', w)
    if problems:
        for p in problems:
            print('FAIL:', p)
        sys.exit(1)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('canonical rows      :', total)
    print('rows with 3m default:', total - non_q)
    print('rows non-quarter    :', non_q, dict(bases))
    for p in proofs:
        print('  proof %-18s computed %10.2f  stated %10.2f' % (p['row'], p['computed'], p['stated']))
    print('written:', OUT)


if __name__ == '__main__':
    main()
