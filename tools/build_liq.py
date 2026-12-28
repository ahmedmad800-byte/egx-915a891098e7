#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء ملف السيولة والتصنيف (liq.json) من مباشر — أساس كل سهم B.

القاعدة المعتمدة (صاحب التطبيق، 27/12/2026):
  B = وسيط قيمة التداول اليومية في آخر 20 جلسة مكتملة ÷ 270.
  أساس كارت «سيولة السوق» (28/12/2026): نفس الوسيط بس على كون الأسماء نفسه اللي بيتحسب عليه
  الفعلي (uN/medU/avg5U/uVal) — الطرفين على نفس عدد الأسهم، واللي مالوش أساس كافي بيتشال من الاتنين.
  التصنيف: ضخمة ≥ 3B · كبيرة من 1.5B لأقل من 3B · عادية < 1.5B.
  حراسات: ممنوع تصنيف في أول 30 دقيقة من الجلسة وآخر 15 دقيقة؛
          B < 2,500 ج/دقيقة ⇒ «سيولة ضعيفة» بدل التصنيف؛
          أقل من 20 جلسة مخزنة ⇒ «بيانات غير كافية» (مع عدد الجلسات).

المصدر: مباشر companyPrices/chartData — طلب عام من غير تسجيل دخول، وفيه لكل يوم
turnover (قيمة التداول الفعلية) وvolume وnumberOfTrades وdailyBestBid/AskPrice.
جلسة اليوم مستثناة من حساب B (قاعدة: ممنوع استخدام قيمة اليوم الجاري).

الاستخدام:
  python3 tools/build_liq.py            # يكتب p/<hash>/liq.json
  python3 tools/build_liq.py --dry      # يطبع الملخص من غير كتابة
"""
import json, os, sys, datetime, statistics, time, urllib.request, concurrent.futures
try:
    from zoneinfo import ZoneInfo
    CAIRO = ZoneInfo('Africa/Cairo')                 # بياخد التوقيت الصيفي المصري لوحده
except Exception:                                    # سقوط: مصر UTC+2 في الشتاء
    CAIRO = datetime.timezone(datetime.timedelta(hours=2))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
API = 'https://www.mubasher.info/api/v1/tadawuly/companyPrices/chartData?symbol=%s'
TAS = 'https://www.mubasher.info/api/v1/tadawuly/companyProfiles/timeAndSales/charts?symbol=%s&sortingOrder=ASC'
AUTH = 'https://www.mubasher.info/api/v1/tadawuly/auth/tadawuly/guest-login'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/158.0'
N_SESS = 20          # عدد الجلسات المكتملة في الأساس
N_LONG = 60          # نافذة المتوسط الطويل
DAY_MIN = 270        # دقائق الجلسة
FLOOR = 2500         # جنيه/دقيقة — تحت كده «سيولة ضعيفة»
T_BIG, T_MID = 3.0, 1.5   # مضاعفات B
FIRST30, LAST15 = 30, 15



def now_cairo():
    return datetime.datetime.now(CAIRO)


def fetch(tk, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(API % tk, headers={'accept': 'application/json', 'user-agent': UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.loads(r.read().decode('utf-8'))
            break
        except Exception as e:                        # فشل شبكة: نعيد المحاولة قبل ما نسقط السهم
            last = e
            j = None
            time.sleep(1.5 * (i + 1))
    if j is None:
        raise last
    rows = []
    for x in (j.get('data') or [])[-90:]:
        rows.append({'d': datetime.datetime.utcfromtimestamp(int(x['time'])).date().isoformat(),
                     'c': x.get('closePrice'), 'ltp': x.get('ltp'), 'o': x.get('open'),
                     'h': x.get('highPrice'), 'l': x.get('lowPrice'), 'vwap': x.get('vwap'),
                     'v': x.get('volume'), 'to': x.get('turnover'), 'n': x.get('numberOfTrades'),
                     'bb': x.get('dailyBestBidPrice'), 'ba': x.get('dailyBestAskPrice'),
                     'ci': x.get('cashInTurnover'), 'co': x.get('cashOutTurnover'),
                     'pc': x.get('previousClose')})
    return rows


def guest_token():
    """توكن ضيف: timeAndSales بيرجع 401 من غيره. الطلب عام ومجاني (زي ما الصفحة نفسها بتعمل)."""
    req = urllib.request.Request(AUTH, data=b'{}', method='POST',
                                 headers={'content-type': 'application/json', 'accept': 'application/json', 'user-agent': UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        j = json.loads(r.read().decode('utf-8'))
    tok = ((j.get('data') or {}).get('token')) or ''
    if not tok:
        raise RuntimeError('guest-login مالوش توكن')
    return tok


def tas(tk, tok, sess_day):
    """سجل الدقائق (time & sales): شمعة لكل دقيقة فيها حجم وقيمة. بيرجع صفوف جلسة اليوم بس."""
    req = urllib.request.Request(TAS % tk, headers={'accept': 'application/json', 'user-agent': UA,
                                                   'authorization': 'Bearer ' + tok})
    with urllib.request.urlopen(req, timeout=45) as r:
        j = json.loads(r.read().decode('utf-8'))
    out = []
    for x in (j.get('data') or []):
        ts = datetime.datetime.fromtimestamp(int(x['date']), CAIRO)
        if ts.date().isoformat() != sess_day:
            continue
        out.append({'t': ts.strftime('%H:%M'), 'p': x.get('closePrice'), 'o': x.get('openPrice'),
                    'q': x.get('volume') or 0, 'v': x.get('turnOver') or 0.0})
    return out


def med(a):
    a = [x for x in a if x is not None]
    return statistics.median(a) if a else None


def main():
    dry = '--dry' in sys.argv
    mk = json.load(open(os.path.join(PD, 'market.json'), encoding='utf-8'))
    pj = json.load(open(os.path.join(PD, 'prices.json'), encoding='utf-8'))
    last_px_day = sorted(pj['days'])[-1]
    tks = sorted({r[0] for r in mk['rows']} | set(pj['days'][last_px_day]['s']))
    meta = {r[0]: {'nm': r[1], 'sec': r[2], 'cap': r[5]} for r in mk['rows']}

    raw, failed = {}, []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        def _one(tk):
            try:
                return tk, fetch(tk)
            except Exception as e:
                return tk, e
        for tk, rows in ex.map(_one, tks):
            if isinstance(rows, Exception):
                failed.append(tk)
            else:
                raw[tk] = rows
    if failed:
        print('فشل سحب %d سهماً: %s' % (len(failed), failed[:8]))
    if len(raw) < 150:                                # بوابة: ملف ناقص ماينزلش
        print('مرفوض: رجع %d سهم بس من %d — الملف القديم بيفضل زي ما هو.' % (len(raw), len(tks)))
        sys.exit(2)

    today = now_cairo().date().isoformat()
    all_dates = sorted({r['d'] for rows in raw.values() for r in rows})
    sess_today = today if today in all_dates else None
    completed = [d for d in all_dates if sess_today is None or d < sess_today]
    cal = completed[-N_SESS:]
    cal60 = completed[-N_LONG:]

    # دقائق الجلسة المنقضية عند لحظة البناء (لحساب قيمة/دقيقة)
    n = now_cairo()
    mins = max(1, min(DAY_MIN, (n.hour * 60 + n.minute) - 600)) if sess_today else DAY_MIN
    guard = None
    if sess_today:
        if mins <= FIRST30:
            guard = 'first30'
        elif mins >= DAY_MIN - LAST15:
            guard = 'last15'

    prev = {}
    try:
        prev = json.load(open(os.path.join(PD, 'liq.json'), encoding='utf-8'))
    except Exception:
        prev = {}
    out = {}
    byd_all = {}          # صفوف كل سهم بالتاريخ — بيستخدمها حساب كون المقارنة تحت
    mkt_today = {'val': 0.0, 'vol': 0.0, 'tr': 0, 'names': 0, 'trN': 0, 'bbN': 0, 'ciN': 0, 'ci': 0.0, 'co': 0.0}
    mkt_daily = {}
    for tk, rows in raw.items():
        byd = {r['d']: r for r in rows}
        byd_all[tk] = byd
        tos = [byd[d]['to'] for d in cal if d in byd]
        # B: وسيط الـ20 جلسة المكتملة (الجلسة اللي السهم ماتداولش فيها = صفر)
        vals = [(byd[d]['to'] if d in byd and (byd[d]['to'] or 0) > 0 else 0.0) for d in cal]
        vals60 = [(byd[d]['to'] if d in byd and (byd[d]['to'] or 0) > 0 else 0.0) for d in cal60]
        v5 = vals[-5:]
        stored = len([d for d in completed if d in byd])
        rec = {'nm': meta.get(tk, {}).get('nm'), 'sec': meta.get(tk, {}).get('sec')}
        if stored < N_SESS:
            rec.update({'ins': 1, 'stored': stored})
        else:
            m20 = med(vals)
            b = m20 / DAY_MIN
            rec.update({'b': round(b, 1), 'n': len([v for v in vals if v > 0]),
                        'oldest': cal[0], 'stored': stored,
                        'm20': round(m20, 0), 'a5': round(sum(v5) / max(1, len(v5)), 0),
                        'm60': round(med(vals60) or 0, 0)})
            rec['tier'] = 'low' if b < FLOOR else None
        _lc = byd.get(cal[-1])
        if _lc:
            rec['l'] = {'d': cal[-1], 'ci': _lc['ci'], 'co': _lc['co'], 'tr': _lc['n'],
                        'bb': _lc['bb'], 'ba': _lc['ba'], 'v': round(_lc['to'] or 0, 0)}
        if sess_today:
            r = byd.get(sess_today)
            if r:
                val = r['to'] or 0.0
                rec['t'] = {'v': round(val, 0), 'q': r['v'] or 0, 'tr': r['n'],
                            'bb': r['bb'], 'ba': r['ba'], 'p': r['ltp'] or r['c'],
                            'ci': r['ci'], 'co': r['co']}
                if 'b' in rec and rec['b'] > 0:
                    pm = val / mins
                    rec['pm'] = round(pm, 0)
                    rec['x'] = round(pm / rec['b'], 2)
        for d in cal60:
            if d in byd:
                mkt_daily[d] = mkt_daily.get(d, 0.0) + (byd[d]['to'] or 0.0)
        out[tk] = rec

    # آخر قيمة متاحة: المصدر بيقطع أفضل طلب/عرض وعدد الصفقات لبعض الأسهم في بعض القراءات،
    # فبنمرّر آخر قيمة شفناها في الجلسة ومعاها وقتها بدل ما الخانة تفضل فاضية.
    carried = 0
    for tk, rec in out.items():
        t = rec.get('t')
        if not t:
            continue
        pt = ((prev.get('s') or {}).get(tk) or {}).get('t') or {}
        for k in ('bb', 'ba', 'tr'):
            if (t.get(k) in (None, 0)) and (pt.get(k) not in (None, 0)):
                t[k] = pt[k]
                t[k + 't'] = pt.get(k + 't') or str(prev.get('asof') or '')[11:16]
                carried += 1
        if t.get('bb') and t.get('ba') and (t.get('bbt') or t.get('bat')):
            t['bt'] = t.get('bbt') or t.get('bat')
    if carried:
        print('تمرير آخر قيمة متاحة: %d خانة' % carried)

    # إجماليات الجلسة تراكمية: المصدر بيرجّع في كل قراءة الأسهم اللي فيها حركة بس،
    # فمجموع قراءة واحدة مش إجمالي السوق. بنحتفظ بأعلى قيمة اتقرأت لكل سهم في الجلسة
    # (وآخر قراءة لو السهم مارجعش خالص)، وبنجمع على كل الأسهم دي، ومبنسمحش للإجمالي ينزل.
    same_sess = bool(sess_today) and (prev.get('asofSess') == sess_today)
    prev_s = (prev.get('s') or {}) if same_sess else {}
    kept = 0
    if sess_today:
        for tk in list(set(list(out.keys()) + list(prev_s.keys()))):
            rec = out.setdefault(tk, dict(prev_s.get(tk) or {}))
            t = rec.get('t')
            pt = (prev_s.get(tk) or {}).get('t') or {}
            if not t:
                if pt:
                    rec['t'] = dict(pt)
                    kept += 1
                continue
            if pt and (pt.get('v') or 0) > (t.get('v') or 0):
                for k in ('v', 'q', 'tr', 'bb', 'ba', 'p', 'ci', 'co', 'bbt', 'bat', 'trt', 'bt'):
                    if pt.get(k) is not None:
                        t[k] = pt[k]
                kept += 1
            if t.get('bb') and t.get('ba') and (t.get('bbt') or t.get('bat')):
                t['bt'] = t.get('bbt') or t.get('bat')
        if kept:
            print('تمرير إجماليات الجلسة: %d سهماً' % kept)

    mkt_today = {'val': 0.0, 'vol': 0.0, 'tr': 0, 'names': 0, 'trN': 0, 'bbN': 0, 'ciN': 0, 'ci': 0.0, 'co': 0.0, 'over500': 0}
    if sess_today:
        for tk, rec in out.items():
            t = rec.get('t')
            if not t:
                continue
            val = t.get('v') or 0.0
            mkt_today['val'] += val
            mkt_today['vol'] += (t.get('q') or 0)
            mkt_today['tr'] += (t.get('tr') or 0)
            mkt_today['names'] += 1
            if val >= 500000:
                mkt_today['over500'] += 1
            if (t.get('tr') or 0) > 0:
                mkt_today['trN'] += 1
            if t.get('bb'):
                mkt_today['bbN'] += 1
            if t.get('ci'):
                mkt_today['ciN'] += 1
                mkt_today['ci'] += (t.get('ci') or 0)
                mkt_today['co'] += (t.get('co') or 0)
    # إعادة حساب معدل السهم بعد التمرير (عشان الأسهم اللي اتاخدت من قراءة أقدم)
    if sess_today:
        for rec in out.values():
            t = rec.get('t')
            if t and rec.get('b'):
                pm = (t.get('v') or 0) / mins
                rec['pm'] = round(pm, 0)
                rec['x'] = round(pm / rec['b'], 2)
    # حرس: الإجمالي ماينزلش خلال نفس الجلسة
    if same_sess:
        pm_ = prev.get('mkt') or {}
        for k in ('val', 'vol', 'tr', 'names', 'over500', 'trN', 'bbN', 'ciN', 'ci', 'co'):
            pv = pm_.get(k)
            if pv is not None and pv > mkt_today.get(k, 0):
                print('حرس التراكم: %s %s ← %s' % (k, mkt_today.get(k), pv))
                mkt_today[k] = pv

    # سجل الدقائق لأسهم التطبيق الـ32 بس (حجم الطلب) — من غير ما يوقف باقي البناء لو فشل
    tas_ok, tas_err = 0, None
    if sess_today:
        try:
            tok = guest_token()
        except Exception as e:
            tok, tas_err = None, 'guest-login: %s' % e
        if tok:
            def _tas(tk):
                try:
                    return tk, tas(tk, tok, sess_today)
                except Exception as e:
                    return tk, e
            app32 = set(pj['days'][last_px_day]['s'])
            mkt_min = {}
            contrib = set()
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                for tk, rows in ex.map(_tas, sorted(out.keys())):
                    if isinstance(rows, Exception) or not rows:
                        continue
                    tas_ok += 1
                    prevp = None
                    for r in rows:
                        mm = r['t']
                        a = mkt_min.get(mm)
                        if not a:
                            a = mkt_min[mm] = {'v': 0.0, 'q': 0.0, 'up': 0.0, 'dn': 0.0}
                        vv = r['v'] or 0
                        a['v'] += vv
                        a['q'] += (r['q'] or 0)
                        pp = r['p']
                        if prevp is not None and pp is not None:
                            if pp > prevp:
                                a['up'] += vv
                            elif pp < prevp:
                                a['dn'] += vv
                        if pp is not None:
                            prevp = pp
                        contrib.add(tk)
                    if tk not in app32:
                        continue
                    rec = out.get(tk) or {}
                    up = sum(r['v'] for i, r in enumerate(rows) if (r['p'] or 0) > (rows[i - 1]['p'] if i else r['o'] or r['p'] or 0))
                    dn = sum(r['v'] for r in rows) - up
                    seq = []
                    for i, r in enumerate(rows):
                        base = rows[i - 1]['p'] if i else (r['o'] or r['p'])
                        d = 'u' if (r['p'] or 0) > (base or 0) else ('d' if (r['p'] or 0) < (base or 0) else 'f')
                        seq.append([r['t'], r['p'], r['q'], round(r['v'], 0), d])
                    b0 = rec.get('b') or 0
                    cb = cm = cn = 0
                    for r in seq:
                        vv = r[3] or 0
                        if b0 > 0 and vv >= T_BIG * b0:
                            cb += 1
                        elif b0 > 0 and vv >= T_MID * b0:
                            cm += 1
                        else:
                            cn += 1
                    rec['tas'] = {'n': len(rows), 'up': round(up, 0), 'dn': round(dn, 0), 'min': seq[-10:],
                                  'all': {'n': len(seq), 'big': cb, 'mid': cm, 'norm': cn}}
                    out[tk] = rec
    print('سجل الدقائق: %d سهماً من %d%s' % (tas_ok, len(out), (' — ' + tas_err) if tas_err else ''))
    # تجميع السوق لكل دقيقة: آخر 10 دقايق، سطر لكل دقيقة (قيمة/كمية كل الأسهم المقروءة فيها)
    min_seq = []
    if sess_today and mkt_min:
        win = sorted(mkt_min)[-10:]
        tot_v = 0.0
        for mm in win:
            a = mkt_min[mm]
            d = 'u' if a['up'] > a['dn'] else ('d' if a['dn'] > a['up'] else 'f')
            min_seq.append([mm, a['q'], round(a['v'], 0), d])
            tot_v += a['v']
        mkt_min_val, mkt_min_n = round(tot_v, 0), len(contrib)
        # تصنيف كل دقايق الجلسة (مش آخر 10) — الأساس: متوسط قيمة الدقيقة في الجلسة
        _avg = (mkt_today['val'] / mins) if mins else 0
        cls_all = {'n': 0, 'big': 0, 'mid': 0, 'norm': 0}
        for mm in sorted(mkt_min):
            vv = mkt_min[mm]['v']
            cls_all['n'] += 1
            if _avg > 0 and vv >= 2 * _avg:
                cls_all['big'] += 1
            elif _avg > 0 and vv >= 1.2 * _avg:
                cls_all['mid'] += 1
            else:
                cls_all['norm'] += 1
        min_at = min_seq[-1][0]
        _h, _m2 = min_at.split(':')
        min_lag = max(0, (n.hour * 60 + n.minute) - (int(_h) * 60 + int(_m2)))
    else:
        mkt_min_val, mkt_min_n, min_at, min_lag = 0.0, 0, None, None
        cls_all = None

    # ---- كون المقارنة: نفس الأسماء في طرفي المقارنة (قرار 28/12/2026) ----
    # الفعلي = مجموع قيمة الجلسة للأسماء اللي عندها أساس محسوب (20 جلسة مخزنة)،
    # والأساس = مجموع نفس الأسماء بالظبط في كل جلسة من الـ20 (اللي ماتداولش فيها = صفر).
    # أي سهم عنده قراءة اليوم من غير أساس كافي بيتشال من الطرفين وبيتكتب في التغطية (uDrop).
    uni_today = sorted([tk for tk, rec in out.items() if rec.get('t')])
    uni_set = {tk for tk in uni_today if (out[tk].get('b') or 0) > 0}
    uni = [tk for tk in uni_today if tk in uni_set]
    dropped = [tk for tk in uni_today if tk not in uni_set]
    uni_val = sum((out[tk]['t'].get('v') or 0.0) for tk in uni)
    u_daily = {d: 0.0 for d in cal60}
    u_day_n = {d: 0 for d in cal60}
    for tk in uni:
        b = byd_all.get(tk) or {}
        for d in cal60:
            if d in b:
                u_daily[d] += (b[d]['to'] or 0.0)
                u_day_n[d] += 1
    u_med20 = med([u_daily[d] for d in cal])
    u_avg5 = sum(u_daily[d] for d in cal[-5:]) / max(1, len(cal[-5:]))
    u_ns = [u_day_n[d] for d in cal]

    mkt = {'sess': sess_today, 'mins': mins, 'guard': guard,
           'val': round(mkt_today['val'], 0), 'vol': mkt_today['vol'], 'tr': mkt_today['tr'],
           'names': mkt_today['names'], 'over500': mkt_today.get('over500', 0),
           'trN': mkt_today['trN'], 'bbN': mkt_today['bbN'], 'ciN': mkt_today['ciN'],
           'ci': round(mkt_today['ci'], 0), 'co': round(mkt_today['co'], 0),
           'avg5': round(sum(mkt_daily.get(d, 0.0) for d in cal[-5:]) / max(1, len(cal[-5:])), 0),
           'med20': round(med([mkt_daily.get(d, 0.0) for d in cal]) or 0, 0),
           'avg60': round(sum(mkt_daily.get(d, 0.0) for d in cal60) / max(1, len(cal60)), 0),
           'cal': cal, 'min': min_seq, 'minVal': mkt_min_val, 'minN': mkt_min_n, 'minTot': len(out),
           'minAt': min_at, 'minLag': min_lag, 'clsAll': cls_all,
           # كون المقارنة (الطرفين على نفس الأسماء) — الأساس المعروض على الكارت
           'uN': len(uni), 'uToday': len(uni_today), 'uDrop': len(dropped), 'uDropList': dropped[:10],
           'uVal': round(uni_val, 0),
           'medU': round(u_med20 or 0, 0), 'avg5U': round(u_avg5, 0),
           'uDayMin': (min(u_ns) if u_ns else None), 'uDayMax': (max(u_ns) if u_ns else None),
           'uFull': len([x for x in u_ns if uni and x == len(uni)])}
    doc = {'src': 'mubasher companyPrices/chartData (طلب عام) — turnover اليومي الفعلي',
           'rule': {'dayMin': DAY_MIN, 'n': N_SESS, 'floor': FLOOR, 'big': T_BIG, 'mid': T_MID,
                    'first30': FIRST30, 'last15': LAST15},
           'asof': now_cairo().isoformat(timespec='seconds'),
           'asofSess': sess_today, 'lastCompleted': cal[-1], 'mkt': mkt, 's': out}
    js = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))

    # ملخص
    ins = [t for t, v in out.items() if v.get('ins')]
    low = [t for t, v in out.items() if v.get('tier') == 'low']
    tiers = {'big': 0, 'mid': 0, 'normal': 0}
    for t, v in out.items():
        if v.get('ins') or v.get('tier') == 'low' or 'x' not in v:
            continue
        tiers['big' if v['x'] >= T_BIG else 'mid' if v['x'] >= T_MID else 'normal'] += 1
    gaps = [t for t, v in out.items() if not v.get('ins') and v.get('n', 0) < N_SESS]
    print('asof', doc['asof'], 'session', sess_today, 'mins', mins, 'guard', guard)
    print('stocks', len(out), '| كفاية 20 جلسة:', len(out) - len(ins), '| غير كافية:', len(ins), ins)
    print('B<2500/min (سيولة ضيقة):', len(low), low[:12])
    print('جلسات ناقصة داخل الـ20 (ماتداولش):', len(gaps), gaps[:15])
    print('tiers today:', tiers)
    print('market today: val %s vol %s trades %s names %s over500 %s' % (mkt['val'], mkt['vol'], mkt['tr'], mkt['names'], mkt['over500']))
    print('market avg5 %s med20 %s' % (mkt['avg5'], mkt['med20']))
    print('كون المقارنة: %d سهماً (اللي عندهم قراءة اليوم %d · اتشالوا %d) · قيمة اليوم على الكون %.0f من %.0f'
          % (mkt['uN'], mkt['uToday'], mkt['uDrop'], mkt['uVal'], mkt['val']))
    print('أساس الكون: med20 %.0f · avg5 %.0f · أسماء في اليوم من %s لـ %s · جلسات كاملة %d من %d'
          % (mkt['medU'], mkt['avg5U'], mkt['uDayMin'], mkt['uDayMax'], mkt['uFull'], len(cal)))
    if not dry:
        tmp = os.path.join(PD, 'liq.json.tmp')
        open(tmp, 'w', encoding='utf-8').write(js)
        os.replace(tmp, os.path.join(PD, 'liq.json'))
        print('wrote liq.json', len(js), 'bytes')
    # مقارنة الأساس (تقريب إغلاق×حجم مقابل turnover) — للتقارير بس
    pj32 = pj['days'][last_px_day]['s']
    diffs = []
    for tk in sorted(pj32):
        rec = out.get(tk) or {}
        if rec.get('ins'):
            continue
        rows = raw.get(tk) or []
        byd = {r['d']: r for r in rows}
        est = [(byd[d]['c'] * byd[d]['v'] if d in byd and byd[d].get('c') and byd[d].get('v') else 0.0) for d in cal]
        be = med(est) / DAY_MIN
        if be > 0 and rec.get('b'):
            diffs.append((tk, rec['b'], round(be, 1), round(rec['b'] / be - 1, 3)))
    moved = [d for d in diffs if (d[1] >= 2500) != (d[2] >= 2500) or
             ((d[1] >= 2500) and ((d[1] >= 3 * 0) and True) and
              ((d[1] / 1) and (('big' if d[1] * 1 >= 0 else ''))))]
    print('--- turnover مقابل إغلاق×حجم (الـ32):')
    print('  متوسط الفرق %6.2f%% · أكبر فرق %s' % (100 * sum(abs(d[3]) for d in diffs) / max(1, len(diffs)),
          max(diffs, key=lambda x: abs(x[3])) if diffs else None))
    # عيّنة للـ32
    for tk in ['ADIB', 'MFPC', 'JUFO', 'CLHO', 'ORAS', 'EGAL']:
        print(tk, json.dumps(out.get(tk), ensure_ascii=False))


if __name__ == '__main__':
    main()
