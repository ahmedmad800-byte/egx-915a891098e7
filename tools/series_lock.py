"""قفل السلسلة الربعية: نسخة واحدة، وهاش بيتحقق، والاختلاف يفشل بصوت عالي.

قاعدة 9 ديسمبر 2026: طول ما فيه نسختين من نفس السلسلة هيفضلوا يختلفوا.
السلسلة نسخة واحدة (quarterly_all.json)، والتطبيق يقرأها، وميخزّنش نسخة تانية.
أي اختلاف في الهاش = فشل صريح، مش متابعة بأرقام محلية.
"""
import hashlib, json, os, sys

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
DATA = os.path.join(BASE, 'quarterly_all.json')
LOCK = os.path.join(BASE, 'series_lock.json')

def digest(path=DATA):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()

def write():
    d = json.load(open(DATA, encoding='utf-8'))
    rows = sum(len(o.get('periods') or []) for o in d.values())
    rec = {'sha256': digest(), 'tickers': len(d), 'period_rows': rows, 'at': '2026-12-09',
           'rule': 'السلسلة نسخة واحدة؛ التطبيق يقرأها وميخزّنش نسخة. الهاش مختلف = فشل صريح.'}
    json.dump(rec, open(LOCK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return rec

def verify():
    if not os.path.exists(LOCK):
        raise SystemExit('قفل السلسلة مش موجود — شغّل tools/series_lock.py')
    rec = json.load(open(LOCK, encoding='utf-8'))
    now = digest()
    if now != rec['sha256']:
        raise SystemExit('فشل: السلسلة اتغيرت من غير تحديث القفل. الهاش القديم %s والجديد %s' % (rec['sha256'][:12], now[:12]))
    return rec

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'verify':
        print('series lock OK', verify()['sha256'][:12])
    else:
        r = write()
        print('series lock written', r['sha256'][:12], 'rows', r['period_rows'])
