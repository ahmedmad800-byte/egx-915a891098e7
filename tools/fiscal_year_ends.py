"""جدول السنة المالية بالتواريخ السارية (قرار 9 ديسمبر 2026).

السنة المالية مش يوم ثابت لكل سهم — بتتحدد **بالتاريخ الساري**. AMOC كانت تنتهي 30 يونيو،
واتحولت لـ31 ديسمبر بموافقة البورصة، والفترة 1/7/2025 – 31/12/2025 انتقالية.
أي حارس بيفترض شهر واحد لكل تيكر بيدي حكم غلط على AMOC.
"""
import json, os, datetime

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
G = json.load(open(os.path.join(BASE, 'quarter_gate.json'), encoding='utf-8'))
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
HW = json.load(open(os.path.join(BASE, 'halves_window.json'), encoding='utf-8'))

# تغييرات مؤكدة بإفصاح/بموافقة البورصة — كل سهم ليه تواريخ سارية
CHANGES = {
    'AMOC': {
        'ends': [
            {'from': None, 'month': 6, 'basis': 'كانت تنتهي 30 يونيو',
             'evidence': 'ترويسة إفصاحات AMOC قبل التحويل (FY2024/25 = يوليو 2024 – يونيو 2025)'},
            {'from': '2025-07-01', 'month': 12, 'basis': 'تحويل السنة المالية لـ31 ديسمبر بموافقة البورصة',
             'evidence': 'إفصاح AMOC: ميزان مقارن 31/12/2025 ص6، وقائمة دخل يناير–سبتمبر 2026 مقابل 2025 ص8'},
        ],
        'transition': {'from': '2025-07-01', 'to': '2025-12-31', 'months': 6,
                       'why': 'الفترة الانتقالية بعد تحويل السنة المالية — مطبوعة، وممنوعة جوّه أي نافذة أرباع'},
        'card': HW['tickers']['AMOC']['card'],
        'window_type': 'two_printed_halves',
    },
}

MONTHS = ['', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def main():
    out = {'at': '2026-12-09',
           'rule': ('السنة المالية بتتحدد بالتاريخ الساري، مش بيوم ثابت لكل سهم. كل سهم ليه قائمة (من تاريخ ⇒ شهر نهاية)، '
                    'والفترة الانتقالية بتتسجل صريحة وممنوعة تدخل أي نافذة أرباع.'),
           'tickers': {}}
    fye = G.get('fiscal_year_end') or {}
    for t, o in Q.items():
        if str(t).startswith('__'):
            continue
        ch = CHANGES.get(t)
        if ch:
            ends = ch['ends']
            note = ch['transition']
            card = ch['card']
            wt = ch['window_type']
        else:
            g = fye.get(t) or {}
            m = g.get('month') or o.get('fiscal_year_end_month') or 12
            ends = [{'from': None, 'month': m, 'basis': 'شهر واحد لكل الفترات',
                     'evidence': g.get('evidence') or o.get('fiscal_year_end_source') or 'غير موثّق'}]
            note = None
            card = []
            wt = 'ttm_quarters'
        # فحوص
        assert all(1 <= e['month'] <= 12 for e in ends), '%s: شهر غير صالح' % t
        fr = [e['from'] for e in ends if e['from']]
        assert fr == sorted(fr), '%s: تواريخ سارية مش مرتبة' % t
        if note:
            a = datetime.date.fromisoformat(note['from']); b = datetime.date.fromisoformat(note['to'])
            m = (b.year - a.year) * 12 + (b.month - a.month) + 1
            assert m == note['months'], '%s: مدة الفترة الانتقالية %d مش %d' % (t, m, note['months'])
            assert d_before(a, ends, note['from']), '%s: الفترة الانتقالية مش مربوطة بتاريخ ساري' % t
            assert card and len(card) >= 2, '%s: كارت السنة المالية ناقص' % t
        out['tickers'][t] = {'ends': ends, 'transition': note, 'card': card, 'window_type': wt,
                             'current_month': ends[-1]['month'],
                             'current_label': MONTHS[ends[-1]['month']],
                             'changes': len(ends) > 1}
    assert 'AMOC' in out['tickers'] and out['tickers']['AMOC']['changes']
    json.dump(out, open(os.path.join(BASE, 'fiscal_year_ends.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    ch = [t for t, v in out['tickers'].items() if v['changes']]
    print('tickers', len(out['tickers']), '| بسنة مالية متغيرة:', ch)


def d_before(a, ends, when):
    """هل التاريخ الساري موجود في الجدول؟"""
    return any(e['from'] == when for e in ends)


if __name__ == '__main__':
    main()
