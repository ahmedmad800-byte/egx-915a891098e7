#!/usr/bin/env python3
"""يبني ملف الماكرو اليومي p/7720a1c09b6aea13dc735626/macro.json.

الأدوات الثلاثة:
  brent      عقد ICE Brent الأمامي بالاسم (مش الرمز المستمر BZ=F)، عشان الرول
             ما يظهرش كأنه هبوط في السعر.
  aluminium  LME Aluminium Cash-Settlement — تقييم سبوت، مالوش عقد ولا رول.
  usdegp     دولار/جنيه سبوت.

المدخلات الخام (كلها مجانية بدون مفتاح) في --raw-dir:
  chain.json        سلسلة عقود برنت من quote.cnbc.com (restQuote لـ@LCO.1..@LCO.6):
                    idx, name, sym (LCOG7), expiry, settle_date, last
  brent_<SYM>.json  نتيجة Yahoo chart للعقد النشط (مثال BZG27.NYM)
  brent_<SYM>.json  للعقد السابق كذلك — يُستخدم لو العقد الجديد أحدث من 20 جلسة
  usdegp.json       نتيجة Yahoo chart لـEGP=X
  al.html           جدول westmetall لـLME Aluminium cash-settlement

القواعد:
  * العقد النشط = أول عقد في السلسلة باقي له أكثر من 5 جلسات لانتهائه؛ في الجلسة
    اللي ينزل فيها لـ5 جلسات يتم الرول للعقد اللي بعده.
  * chg_pct دايماً جوه عقد واحد (إغلاق مقابل الإغلاق السابق لنفس العقد)، مش بين عقدين.
  * vol20_pct = الانحراف المعياري (عينة، n-1) لآخر 20 تغير يومي مكتمل قبل جلسة
    النهاردة، من نفس العقد؛ لو العقد أحدث من كده يُستخدم تقلب العقد السابق
    وvol20_contract يقول كده.
  * roll = آخر تغيير عقد: {from, to, date}.

التشغيل:
  python3 tools/macro_build.py --raw-dir /tmp/macro_raw --out p/7720a1c09b6aea13dc735626/macro.json
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics

MONTH_CODE = {'Jan': 'F', 'Feb': 'G', 'Mar': 'H', 'Apr': 'J', 'May': 'K', 'Jun': 'M',
              'Jul': 'N', 'Aug': 'Q', 'Sep': 'U', 'Oct': 'V', 'Nov': 'X', 'Dec': 'Z'}

METHOD = ("value = آخر إغلاق/تسوية يومية. chg_pct = آخر قيمة مقابل السابقة، محسوب جوه نفس العقد "
          "(مفيش انتقال بين عقدين). vol20_pct = الانحراف المعياري (عينة، n-1) للتغيرات اليومية "
          "في آخر 20 جلسة مكتملة قبل جلسة النهاردة، من نفس العقد. alert = true لما "
          "|chg_pct| > vol20_pct.")


def business_days_between(start, end):
    """عدد أيام العمل في (start, end]. أيام العمل = الاثنين-الجمعة (بدون إجازات البورصة)."""
    n, d = 0, start + dt.timedelta(days=1)
    while d <= end:
        if d.weekday() < 5:
            n += 1
        d += dt.timedelta(days=1)
    return n


def parse_contract(name):
    """'ICE Brent Crude (Feb'27)' -> ('Feb', '27')."""
    m = re.search(r"\(([A-Z][a-z]{2})'(\d{2})\)", name or '')
    if not m:
        raise SystemExit('مش قادر أقرأ اسم العقد: %r' % name)
    return m.group(1), m.group(2)


def yahoo_symbol(mon, yy):
    return 'BZ%s%s.NYM' % (MONTH_CODE[mon], yy)


def load_series(path):
    """Yahoo chart result -> [(date, close)] مرتبة بالتاريخ."""
    raw = json.load(open(path, encoding='utf-8'))
    if 'chart' in raw:
        raw = raw['chart']['result'][0]
    quote = raw['indicators']['quote'][0]
    rows = [(dt.datetime.utcfromtimestamp(t).date(), c)
            for t, c in zip(raw['timestamp'], quote['close']) if c is not None]
    rows.sort()
    if len(rows) < 3:
        raise SystemExit('سلسلة قصيرة أوي في %s' % path)
    return rows


def stats(rows):
    """(value, prev, chg_pct, vol20, n_used) — التقلب من التغيرات المكتملة قبل النهاردة."""
    closes = [c for _, c in rows]
    changes = [(closes[i] / closes[i - 1] - 1) * 100 for i in range(1, len(closes))]
    today = changes[-1]
    hist = changes[-21:-1]
    vol = statistics.stdev(hist) if len(hist) >= 2 else None
    return closes[-1], closes[-2], today, vol, len(hist)


def parse_aluminium(path):
    """جدول westmetall -> [(date, LME Aluminium cash-settlement)]."""
    html = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>', '', c).strip()
                 for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)]
        if len(cells) >= 2 and re.match(r'^\d{2}\. \w+ \d{4}$', cells[0]):
            d = dt.datetime.strptime(cells[0], '%d. %B %Y').date()
            out.append((d, float(cells[1].replace(',', ''))))
    out.sort()
    if len(out) < 25:
        raise SystemExit('جدول الألومنيوم فيه %d صف بس' % len(out))
    return out


def build(raw_dir, out_path):
    chain = json.load(open(os.path.join(raw_dir, 'chain.json'), encoding='utf-8'))
    chain.sort(key=lambda c: c['idx'])
    session = dt.date.fromisoformat(chain[0]['settle_date'])

    # العقد النشط: أول عقد باقي له أكثر من 5 جلسات
    active_idx = None
    for i, c in enumerate(chain):
        if business_days_between(session, dt.date.fromisoformat(c['expiry'])) > 5:
            active_idx = i
            break
    if active_idx is None:
        raise SystemExit('كل عقود السلسلة قريبة من الانتهاء — وسّع السلسلة')

    active = chain[active_idx]
    mon, yy = parse_contract(active['name'])
    ysym = yahoo_symbol(mon, yy)
    rows = load_series(os.path.join(raw_dir, 'brent_%s.json' % ysym.split('.')[0]))
    value, prev, chg, vol, n_used = stats(rows)
    vol_contract = ysym

    if n_used < 20:
        # العقد الحالي لسه مكملش 20 جلسة: تقلب العقد السابق يبقى المرجع
        if active_idx == 0:
            vol_contract = '%s (عنده %d جلسة مكتملة بس)' % (ysym, n_used)
        else:
            pmon, pyy = parse_contract(chain[active_idx - 1]['name'])
            prev_sym = yahoo_symbol(pmon, pyy)
            prev_path = os.path.join(raw_dir, 'brent_%s.json' % prev_sym.split('.')[0])
            if not os.path.exists(prev_path):
                raise SystemExit('العقد الحالي عنده %d جلسة بس، ومحتاج سلسلة العقد السابق: %s'
                                 % (n_used, prev_path))
            prows = load_series(prev_path)
            _, _, _, vol, pn = stats(prows)
            vol_contract = ('%s (العقد السابق — العقد الحالي عنده %d جلسة مكتملة بس)'
                            % (prev_sym, n_used))

    nxt = chain[active_idx + 1] if active_idx + 1 < len(chain) else None

    # الألومنيوم: سبوت LME، مفيش عقد
    al_rows = parse_aluminium(os.path.join(raw_dir, 'al.html'))
    al_value, al_prev, al_chg, al_vol, al_n = stats(al_rows)

    # دولار/جنيه
    fx_rows = load_series(os.path.join(raw_dir, 'usdegp.json'))
    fx_value, fx_prev, fx_chg, fx_vol, fx_n = stats(fx_rows)

    # الرول: نقارن العقد النشط بالمكتوب في الملف القديم
    old = None
    if os.path.exists(out_path):
        try:
            old = json.load(open(out_path, encoding='utf-8'))
        except Exception:
            old = None
    roll = (old or {}).get('roll')
    old_sym = ((old or {}).get('m', {}).get('brent') or {}).get('yahoo_sym')
    if old_sym and old_sym != ysym:
        roll = {'from': ((old or {}).get('m', {}).get('brent') or {}).get('contract') or old_sym,
                'to': active['name'], 'date': session.isoformat(),
                'note': 'اتغيّر العقد 5 جلسات قبل الانتهاء؛ التغير محسوب جوه العقد الجديد.'}

    out = {
        'asof': dt.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        'session': session.isoformat(),
        'method': METHOD,
        'sources': ("برنت: عقد ICE Brent الأمامي بالاسم — السلسلة من quote.cnbc.com (@LCO.n)، "
                    "الإغلاقات اليومية من Yahoo Finance chart API. "
                    "الألومنيوم: LME Aluminium Cash-Settlement من westmetall.com. "
                    "دولار/جنيه: Yahoo Finance chart API (EGP=X). كلها مجانية بدون مفتاح."),
        'm': {
            'brent': {
                'name': 'برنت',
                'unit': 'USD/barrel',
                'instrument': 'ICE Brent future — الشهر الأمامي بالاسم (مش الرمز المستمر)',
                'contract': active['name'],
                'ice_sym': active.get('sym'),
                'yahoo_sym': ysym,
                'expiry': active['expiry'],
                'sessions_left': business_days_between(session, dt.date.fromisoformat(active['expiry'])),
                'next_contract': (nxt or {}).get('name'),
                'next_expiry': (nxt or {}).get('expiry'),
                'date': rows[-1][0].isoformat(),
                'value': round(value, 4),
                'prev_close': round(prev, 4),
                'chg_pct': round(chg, 3),
                'vol20_pct': None if vol is None else round(vol, 3),
                'vol20_contract': vol_contract,
                'alert': (vol is not None and abs(chg) > vol),
                'source': 'cnbc:@LCO.n + yahoo:%s' % ysym,
            },
            'aluminium': {
                'name': 'الألومنيوم',
                'unit': 'USD/ton',
                'instrument': 'LME Aluminium Cash-Settlement — تقييم سبوت، مالوش عقد ولا رول',
                'date': al_rows[-1][0].isoformat(),
                'value': round(al_value, 4),
                'prev_close': round(al_prev, 4),
                'chg_pct': round(al_chg, 3),
                'vol20_pct': None if al_vol is None else round(al_vol, 3),
                'alert': (al_vol is not None and abs(al_chg) > al_vol),
                'source': 'westmetall:LME_Al_cash',
            },
            'usdegp': {
                'name': 'دولار/جنيه',
                'unit': 'EGP per USD',
                'instrument': 'سبوت دولار/جنيه',
                'date': fx_rows[-1][0].isoformat(),
                'value': round(fx_value, 4),
                'prev_close': round(fx_prev, 4),
                'chg_pct': round(fx_chg, 3),
                'vol20_pct': None if fx_vol is None else round(fx_vol, 3),
                'alert': (fx_vol is not None and abs(fx_chg) > fx_vol),
                'source': 'yahoo:EGP=X',
            },
        },
        'roll': roll,
    }
    with open(out_path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-dir', default='/tmp/macro_raw')
    ap.add_argument('--out', default='p/7720a1c09b6aea13dc735626/macro.json')
    ap.add_argument('--plan', action='store_true',
                    help='اطبع رموز Yahoo المطلوب جلبها (أول 3 عقود) واخرج')
    a = ap.parse_args()
    if a.plan:
        chain = json.load(open(os.path.join(a.raw_dir, 'chain.json'), encoding='utf-8'))
        chain.sort(key=lambda c: c['idx'])
        syms = []
        for c in chain[:3]:
            mon, yy = parse_contract(c['name'])
            syms.append(yahoo_symbol(mon, yy))
        print(' '.join(syms))
        return
    out = build(a.raw_dir, a.out)
    for k, v in out['m'].items():
        print('%-9s %-10s %8s  chg %+6.2f%%  vol20 %s  alert %s' % (
            k, v['date'], v['value'], v['chg_pct'], v['vol20_pct'], v['alert']))
    print('session %s | contract %s | roll %s' % (out['session'], out['m']['brent']['contract'], out['roll']))
    print('wrote', a.out)


if __name__ == '__main__':
    main()
