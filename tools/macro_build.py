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

ALERT_MULT = 1.5   # عتبة التنبيه = 1.5 × تقلب 20 جلسة (قرار main 16/12)

METHOD = ("value = آخر إغلاق/تسوية يومية. chg_pct = آخر قيمة مقابل السابقة، محسوب جوه نفس العقد "
          "(مفيش انتقال بين عقدين). vol20_pct = الانحراف المعياري (عينة، n-1) للتغيرات اليومية "
          "في آخر 20 جلسة مكتملة قبل جلسة النهاردة، من نفس العقد. "
          "alert = true لما |chg_pct| > 1.5 × vol20_pct.")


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
    """Yahoo chart result -> [(date, open, high, low, close)] مرتبة بالتاريخ."""
    raw = json.load(open(path, encoding='utf-8'))
    if 'chart' in raw:
        raw = raw['chart']['result'][0]
    q = raw['indicators']['quote'][0]
    rows = []
    for t, o, h, l, c in zip(raw['timestamp'], q['open'], q['high'], q['low'], q['close']):
        if c is None:
            continue
        rows.append((dt.datetime.utcfromtimestamp(t).date(), o, h, l, c))
    rows.sort()
    if len(rows) < 3:
        raise SystemExit('سلسلة قصيرة أوي في %s' % path)
    return rows


def bad_print_indices(rows):
    """فهارس البارات اللي فيها بصمة طبعة فاسدة: open == close (بسماحية 0.05% — قرار main 22/12،
    بعد شمعة 21/12 اللي كانت 52.6303/52.6256)، والمدى أعلى من 1%، والإغلاق بعيد أكتر من 1%
    عن الإغلاق اللي قبله. آخر بار عمره ما يتحسب."""
    idx = []
    for i in range(1, len(rows) - 1):
        d, o, h, l, c = rows[i]
        prev_c = rows[i - 1][-1]
        if (o is not None and c and abs(o - c) <= 0.0005 * abs(c) and h is not None
                and abs(h - c) > 0.01 * c and abs(c / prev_c - 1) > 0.01):
            idx.append(i)
    return idx


def drop_bad_prints(rows, days=30):
    """يرجّع (rows, dropped, unfiltered).
    طبعة واحدة في الشهر تتشال وتتسجل؛ لو ظهرت طبعة تانية في نفس الشهر مانفلترش
    خالص ونرجّعها في unfiltered عشان تتقرر من main."""
    idx = bad_print_indices(rows)
    last = rows[-1][0]
    recent = [i for i in idx if rows[i][0] >= last - dt.timedelta(days=days)]
    rec = lambda i: {'date': rows[i][0].isoformat(), 'open': rows[i][1], 'high': rows[i][2],
                     'low': rows[i][3], 'close': rows[i][4]}
    if len(recent) >= 2:
        # قرار main 22/12: البصمة الموسّعة حماية عامة، فكل بار مطابق بيتشال ويتسجل —
        # ماينفعش نسيب طبعة فاسدة معروفة جوه القيمة. بنسجل عدد المطابقات عشان يبان.
        out2, dropped2 = [rows[0]], []
        for i in range(1, len(rows) - 1):
            if i in idx:
                dropped2.append(dict(rec(i), reason='بصمة طبعة فاسدة (قاعدة موسّعة 22/12: افتتاح=إقفال ±0.05% + مدى >1% + إقفال بعيد >1%) — اتشالت؛ عدد المطابقات في 30 يوم: ' + str(len(recent))))
                continue
            out2.append(rows[i])
        out2.append(rows[-1])
        return out2, dropped2, []
    out, dropped = [rows[0]], []
    for i in range(1, len(rows) - 1):
        if i in idx:
            dropped.append(dict(rec(i), reason='open == close والمدى أوسع من 1% والإغلاق بعيد >1% عن السابق — طبعة فاسدة، اتشالت من حساب التغير والتقلب'))
            continue
        out.append(rows[i])
    out.append(rows[-1])
    return out, dropped, []


def drop_forming_bar(rows, tz):
    """آخر شمعة في سلسلة يومية ممكن تكون لسه بتتكوّن (لو تاريخها = تاريخ النهاردة في توقيت السوق).
    القاعدة (قرار المالك 20/12): القيمة لازم تكون إقفال جلسة مكتملة، فالشمعة الجارية تتشال."""
    try:
        from zoneinfo import ZoneInfo
        today = dt.datetime.now(ZoneInfo(tz)).date()
    except Exception:
        today = dt.datetime.utcnow().date()
    if rows and rows[-1][0] >= today:
        dropped = {'date': rows[-1][0].isoformat(), 'close': rows[-1][4],
                   'reason': 'شمعة لسه بتتكوّن (تاريخها %s في %s) — اتشالت، والقيمة من آخر شمعة مكتملة'
                             % (rows[-1][0].isoformat(), tz)}
        return rows[:-1], dropped
    return rows, None


def stats(closes):
    """(value, prev, chg_pct, vol20, n_used) — التقلب من التغيرات المكتملة قبل النهاردة."""
    changes = [(closes[i] / closes[i - 1] - 1) * 100 for i in range(1, len(closes))]
    today = changes[-1]
    hist = changes[-21:-1]
    vol = statistics.stdev(hist) if len(hist) >= 2 else None
    return closes[-1], closes[-2], today, vol, len(hist)


def parse_aluminium(path):
    """جدول westmetall -> [(date, cash_settlement, three_month)].
    الأساس بقى عقد الـ3 شهور (16/12) والتسوية النقدية بتتسجل جنبه عشان السكويز يفضل ظاهر."""
    html = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>', '', c).strip()
                 for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)]
        if len(cells) >= 3 and re.match(r'^\d{2}\. \w+ \d{4}$', cells[0]):
            d = dt.datetime.strptime(cells[0], '%d. %B %Y').date()
            out.append((d, float(cells[1].replace(',', '')), float(cells[2].replace(',', ''))))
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
    rows, brent_dropped, brent_unfiltered = drop_bad_prints(rows)
    rows, brent_forming = drop_forming_bar(rows, 'Europe/London')
    value, prev, chg, vol, n_used = stats([r[-1] for r in rows])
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
            prows = drop_bad_prints(prows)[0]
            _, _, _, vol, pn = stats([r[-1] for r in prows])
            vol_contract = ('%s (العقد السابق — العقد الحالي عنده %d جلسة مكتملة بس)'
                            % (prev_sym, n_used))

    nxt = chain[active_idx + 1] if active_idx + 1 < len(chain) else None

    # الألومنيوم: سبوت LME، مفيش عقد
    al_rows = parse_aluminium(os.path.join(raw_dir, 'al.html'))
    al_cash = [r[1] for r in al_rows]
    al_3m = [r[2] for r in al_rows]
    al_value, al_prev, al_chg, al_vol, al_n = stats(al_3m)
    cash_value, cash_prev, cash_chg, cash_vol, _ = stats(al_cash)

    # دولار/جنيه
    fx_rows = load_series(os.path.join(raw_dir, 'usdegp.json'))
    fx_rows, fx_dropped, fx_unfiltered = drop_bad_prints(fx_rows)
    fx_rows, fx_forming = drop_forming_bar(fx_rows, 'UTC')
    fx_value, fx_prev, fx_chg, fx_vol, fx_n = stats([r[-1] for r in fx_rows])
    fx_src = 'yahoo:EGP=X'
    fx_cbe = None
    fx_basis_date = fx_rows[-1][0]
    fx_meta = {}
    # المصدر الأساسي للدولار/جنيه: البنك المركزي المصري (قرار main 22/12).
    # القيمة = متوسط (شراء+بيع)/2 لكل يوم نشره المركزي؛ Yahoo احتياطي لو الملف مش موجود.
    cbe_path = os.path.join(raw_dir, 'cbe_fx.json')
    if os.path.exists(cbe_path):
        try:
            cbe = json.load(open(cbe_path, encoding='utf-8'))
            ser = sorted(cbe.get('series') or [], key=lambda r: r['date'])
            if len(ser) >= 2:
                fx_cbe = ser
                mids = [float(r['mid']) for r in ser]
                fx_value, fx_prev, fx_chg, fx_vol, fx_n = stats(mids)
                fx_basis_date = dt.date.fromisoformat(ser[-1]['date'])
                fx_src = 'cbe:USD (buy/sell/mid)'
                fx_meta = {'buy': ser[-1]['buy'], 'sell': ser[-1]['sell'], 'mid': ser[-1]['mid'],
                           'value_basis': 'متوسط (شراء + بيع) / 2',
                           'source_url': cbe.get('url'),
                           'series_days': len(ser),
                           'series_range': [ser[0]['date'], ser[-1]['date']],
                           'prev_day': {'date': ser[-2]['date'], 'buy': ser[-2]['buy'], 'sell': ser[-2]['sell'], 'mid': ser[-2]['mid']}}
        except Exception as exc:
            print('CBE series unreadable, falling back to Yahoo:', exc)
            fx_cbe = None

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

    latest = max(rows[-1][0], al_rows[-1][0], fx_basis_date)
    out = {
        'asof': dt.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        'session': latest.isoformat(),
        'method': METHOD,
        'alert_rule': {
            'multiplier': ALERT_MULT,
            'since': '2026-12-16',
            'reason': 'التنبيه على 1.5× تقلب 20 جلسة بدل 1× — حركة عادية في أداة هادية كانت بتطلّع تنبيه وتعلّم المستخدم يتجاهل الكارت',
        },
        'sources': ("برنت: عقد ICE Brent الأمامي بالاسم — السلسلة من quote.cnbc.com (@LCO.n)، "
                    "الإغلاقات اليومية من Yahoo Finance chart API. "
                    "الألومنيوم: LME Aluminium Cash-Settlement من westmetall.com. "
                    "دولار/جنيه: البنك المركزي المصري — Average Market Rate in EGP (شراء/بيع، والقيمة = المتوسط)، "
                    "وYahoo Finance chart API (EGP=X) احتياطي لو قراءة المركزي مش متاحة. كلها مجانية بدون مفتاح."),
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
                'basis': 'إقفال جلسة مكتملة',
                'value': round(value, 4),
                'prev_close': round(prev, 4),
                'chg_pct': round(chg, 3),
                'vol20_pct': None if vol is None else round(vol, 3),
                'vol20_contract': vol_contract,
                'alert_threshold_pct': None if vol is None else round(ALERT_MULT * vol, 3),
                'alert': (vol is not None and abs(chg) > ALERT_MULT * vol),
                **({'dropped_bars': brent_dropped} if brent_dropped else {}),
                **({'forming_bar_dropped': brent_forming} if brent_forming else {}),
                **({'bad_prints_unfiltered': brent_unfiltered} if brent_unfiltered else {}),
                'source': 'cnbc:@LCO.n + yahoo:%s' % ysym,
            },
            'aluminium': {
                'name': 'الألومنيوم',
                'unit': 'USD/ton',
                'instrument': 'LME Aluminium 3-month هو أساس القيمة والتغير والتنبيه؛ التسوية النقدية مسجلة جنبه',
                'alert_basis': 'LME Aluminium 3-month',
                'date': al_rows[-1][0].isoformat(),
                'value': round(al_value, 4),
                'prev_close': round(al_prev, 4),
                'chg_pct': round(al_chg, 3),
                'vol20_pct': None if al_vol is None else round(al_vol, 3),
                'alert_threshold_pct': None if al_vol is None else round(ALERT_MULT * al_vol, 3),
                'alert': (al_vol is not None and abs(al_chg) > ALERT_MULT * al_vol),
                'cash': {
                    'date': al_rows[-1][0].isoformat(),
                    'value': round(cash_value, 4),
                    'prev_close': round(cash_prev, 4),
                    'chg_pct': round(cash_chg, 3),
                    'vol20_pct': None if cash_vol is None else round(cash_vol, 3),
                },
                'cash_premium': round(cash_value - al_value, 2),
                'cash_premium_prev': round(cash_prev - al_prev, 2),
                'basis_change': {
                    'date': '2026-12-16',
                    'from': 'LME Aluminium Cash-Settlement',
                    'to': 'LME Aluminium 3-month',
                    'reason': 'التسوية النقدية بيتحركها السكويز (15/12: −9.80% كاش مقابل −1.68% على الـ3 شهور)؛ التنبيه بقى على الـ3 شهور والكاش والعلاوة لسه مسجلين',
                },
                'source': 'westmetall:LME_Al_3m (cash also recorded)',
            },
            'usdegp': {
                'name': 'دولار/جنيه',
                'unit': 'EGP per USD',
                'instrument': 'سبوت دولار/جنيه',
                'date': fx_basis_date.isoformat(),
                'basis': 'إقفال جلسة مكتملة',
                'value': round(fx_value, 4),
                'prev_close': round(fx_prev, 4),
                'chg_pct': round(fx_chg, 3),
                'vol20_pct': None if fx_vol is None else round(fx_vol, 3),
                'alert_threshold_pct': None if fx_vol is None else round(ALERT_MULT * fx_vol, 3),
                'alert': (fx_vol is not None and abs(fx_chg) > ALERT_MULT * fx_vol),
                'source': fx_src,
                **fx_meta,
                **({'dropped_bars': fx_dropped} if fx_dropped else {}),
                **({'forming_bar_dropped': fx_forming} if fx_forming else {}),
                **({'bad_prints_unfiltered': fx_unfiltered} if fx_unfiltered else {}),
            },
        },
        'roll': roll,
    }
    # فحص الأساس: تاريخ القيمة لازم يكون جلسة مكتملة (أقدم من تاريخ النهاردة في توقيت السوق)
    def _today(tz):
        try:
            from zoneinfo import ZoneInfo
            return dt.datetime.now(ZoneInfo(tz)).date()
        except Exception:
            return dt.datetime.utcnow().date()
    b_ok = dt.date.fromisoformat(rows[-1][0].isoformat()) < _today('Europe/London')
    f_ok = dt.date.fromisoformat(fx_basis_date.isoformat()) <= _today('UTC')
    out['checks'] = {'basis_completed': bool(b_ok and f_ok),
                     'brent_basis_date': rows[-1][0].isoformat(),
                     'brent_today_london': _today('Europe/London').isoformat(),
                     'usdegp_basis_date': fx_basis_date.isoformat(),
                     'usdegp_source': fx_src,
                     'usdegp_today_utc': _today('UTC').isoformat()}
    print('BASIS %s: brent %s < %s | usdegp %s <= %s' % (
        'OK' if (b_ok and f_ok) else 'FAIL',
        rows[-1][0].isoformat(), _today('Europe/London').isoformat(),
        fx_basis_date.isoformat(), _today('UTC').isoformat()))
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
