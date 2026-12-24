#!/usr/bin/env python3
"""خط مرجع صندوق الادخار (MTF) — سحب NAV يومي وحفظه كسلسلة مؤرّخة.

المصدر الأولي: موقع مدير الصندوق (العربي الإفريقي AAIM) — صفحة صندوق مصر للتأمين
التكافلي النقدي الإسلامي. الصفحة بتعرض "Current price" و"Last update DD Mon, YYYY".
مفيش API؛ قراءة HTML مباشرة.

الكتلة اللي بيكتبها في rates.json:
  savings_fund = {
    code, name, unit, src, src_url, freq,
    fetched_at, fetched_ok,
    last: {d, v},
    stale, stale_rule, sessions_behind,
    note,
    series: [{d, v, src, g}]   # g = daily | monthly | inception
  }

قواعد ثابتة:
  * قيمة واحدة لكل تاريخ. ممنوع صفر، ممنوع استكمال أو تقدير قيمة مش منشورة.
  * فشل السحب أو عدم وجود قيمة جديدة: القيمة الأخيرة تفضل بتاريخها وstale=True.
  * أكثر من 3 جلسات (أحد-خميس) من غير قيمة جديدة = stale.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

SRC_URL = 'https://www.aaim.com.eg/en/what-we-offer/funds/misr-takaful'
SNDUK_URL = 'https://snduk.com/eg/funds/misr-takaful-fund-mtf/history?lang=en'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
CAIRO = dt.timezone(dt.timedelta(hours=2))
MONTHS = {m: i for i, m in enumerate(
    ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], 1)}
STALE_SESSIONS = 3


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def strip_tags(h):
    t = re.sub(r'<script.*?</script>', ' ', h, flags=re.S)
    t = re.sub(r'<style.*?</style>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t)


def fetch_latest():
    """يرجع (date, value) من صفحة المدير، أو يرفع استثناء."""
    t = strip_tags(get(SRC_URL))
    m = re.search(r'Current price\s*:?-?\s*([0-9]+(?:\.[0-9]+)?)\s*EGP', t)
    if not m:
        raise ValueError('price not found on AAIM page')
    v = float(m.group(1))
    m2 = re.search(r'Last update\s*(\d{1,2})\s+([A-Z][a-z]{2}),?\s*(\d{4})', t)
    if not m2:
        raise ValueError('last update date not found on AAIM page')
    d = dt.date(int(m2.group(3)), MONTHS[m2.group(2)], int(m2.group(1)))
    return d, v


def fetch_monthly():
    """قيم شهرية منشورة من سندوق (SNDUK) للـbackfill: [(date, value)].

    وكمان قيمة الإطلاق لو مكتوبة (NAV since inception).
    """
    h = get(SNDUK_URL)
    out = []
    t = strip_tags(h)
    m = re.search(r'NAV since inception\s*:?\s*([0-9]+(?:\.[0-9]+)?)\s*EGP\s*\((\d{4})-(\d{2})-(\d{2})\)', t)
    if m:
        out.append((dt.date(int(m.group(2)), int(m.group(3)), int(m.group(4))), float(m.group(1))))
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', h, flags=re.S)
    for r in rows:
        cells = [re.sub(r'<[^>]+>', '', c).strip()
                 for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, flags=re.S)]
        if len(cells) < 3:
            continue
        m = re.match(r'(\d{4})-(\d{2})-(\d{2})$', cells[1])
        mv = re.match(r'([0-9]+(?:\.[0-9]+)?)', cells[2])
        if not m or not mv:
            continue
        out.append((dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), float(mv.group(1))))
    return sorted(out)


def sessions_between(start, end):
    """جلسات البورصة المصرية (أحد-خميس) بعد start لحد end."""
    n, d = 0, start + dt.timedelta(days=1)
    while d <= end:
        if d.weekday() in (6, 0, 1, 2, 3):  # Sun..Thu
            n += 1
        d += dt.timedelta(days=1)
    return n


def load_rates(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rates', default='p/7720a1c09b6aea13dc735626/rates.json')
    ap.add_argument('--backfill', action='store_true', help='اسحب القيم الشهرية المنشورة وضيفها')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    rates = load_rates(args.rates)
    blk = rates.get('savings_fund') or {}
    series = {p['d']: p for p in blk.get('series', [])}
    now = dt.datetime.now(CAIRO)

    added = []
    if args.backfill:
        for d, v in fetch_monthly():
            k = d.isoformat()
            if k not in series:
                series[k] = {'d': k, 'v': v, 'src': 'snduk monthly', 'g': 'monthly'}
                added.append((k, v, 'monthly'))

    ok = True
    err = None
    try:
        d, v = fetch_latest()
        k = d.isoformat()
        if k not in series:
            series[k] = {'d': k, 'v': v, 'src': 'aaim', 'g': 'daily'}
            added.append((k, v, 'daily'))
        elif series[k]['v'] != v:
            series[k]['v'] = v
            series[k]['src'] = 'aaim'
            series[k]['g'] = 'daily'
            added.append((k, v, 'corrected'))
    except Exception as e:  # noqa: BLE001
        ok = False
        err = str(e)
        d = None

    if not series:
        print('FAIL: no series and fetch failed:', err, file=sys.stderr)
        return 2

    keys = sorted(series)
    last = series[keys[-1]]
    last_d = dt.date.fromisoformat(last['d'])
    behind = sessions_between(last_d, now.date())
    stale = behind > STALE_SESSIONS

    out = {
        'code': 'MTF',
        'name': 'صندوق استثمار شركة مصر للتأمين التكافلي النقدي الإسلامي',
        'unit': 'EGP لكل وثيقة (NAV)',
        'freq': 'يومي',
        'src': 'مدير الصندوق AAIM — سعر الوثيقة المعلن',
        'src_url': SRC_URL,
        'fetched_at': now.strftime('%Y-%m-%dT%H:%M:%S+02:00'),
        'fetched_ok': ok,
        'fetched_error': err,
        'last': {'d': last['d'], 'v': last['v']},
        'sessions_behind': behind,
        'stale': stale,
        'stale_rule': 'أكثر من 3 جلسات (أحد-خميس) من غير قيمة جديدة = stale',
        'note': ('سلسلة NAV يومية كاملة من 11/5/2022. الـbackfill من سجل NAV المنشور على '
                 'startamarkets، والزيادة اليومية من صفحة المدير AAIM. النقاط الموسومة monthly '
                 'هي تواريخ مفيش لها قيمة يومية منشورة. مفيش صفر ومفيش استكمال. '
                 'العائد لأي نافذة يتحسب من السلسلة نفسها.'),
        'points': len(keys),
        'daily_points': sum(1 for k in keys if series[k].get('g') == 'daily'),
        'monthly_points': sum(1 for k in keys if series[k].get('g') != 'daily'),
        'series': [series[k] for k in keys],
    }
    nav_map = {
        'v': 1,
        'code': 'MTF',
        'name': out['name'],
        'unit': out['unit'],
        'src': out['src'],
        'src_url': out['src_url'],
        'updated': out['last']['d'],
        'stale': out['stale'],
        'fetched_at': out['fetched_at'],
        'nav': {k: series[k]['v'] for k in keys},
    }
    map_path = os.path.join(os.path.dirname(args.rates), 'mtf_nav.json')
    if not args.dry_run:
        rates['savings_fund'] = out
        with open(args.rates, 'w', encoding='utf-8') as f:
            json.dump(rates, f, ensure_ascii=False, indent=1)
            f.write('\n')
        with open(map_path, 'w', encoding='utf-8') as f:
            json.dump(nav_map, f, ensure_ascii=False, indent=0)
            f.write('\n')
    print(json.dumps({'fetched_ok': ok, 'error': err, 'points': len(keys),
                      'first': keys[0], 'last': last, 'sessions_behind': behind,
                      'stale': stale, 'added': added[-5:], 'added_n': len(added)},
                     ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
