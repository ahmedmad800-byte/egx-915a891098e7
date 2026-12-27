#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تحديث live.json (السعر اللحظي لأسهم التطبيق) من مباشر — نفس الـschema بالحرف.

الشكل المطلوب (زي ما التطبيق بيقراه في loadLive):
  {"asof":"2026-12-27T13:05:00+02:00","s":{"ADIB":{"p":45.6,"ch":-0.35}, ...}}

قواعد ثابتة:
  - بيكتب live.json بس. ممنوع يكتب قراءة جلسة في prices.json (الإغلاق 15:15 شغله لوحده).
  - لو أقل من 30 سهماً رجع من 32، مايكتبش ملف ناقص (exit 2) — الدورة اللي بعدها بتحاول تاني.
  - مفيش تغيير في الشكل ولا في المفاتيح: p = آخر سعر، ch = نسبة التغير %.

الاستخدام:
  python3 tools/build_live.py            # يكتب p/<hash>/live.json
  python3 tools/build_live.py --out /tmp/x.json
"""
import json, os, sys, datetime, urllib.request, concurrent.futures
try:
    from zoneinfo import ZoneInfo
    CAIRO = ZoneInfo('Africa/Cairo')
except Exception:
    CAIRO = datetime.timezone(datetime.timedelta(hours=2))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
API = 'https://www.mubasher.info/api/v1/tadawuly/companyPrices/chartData?symbol=%s'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/158.0'
MIN_OK = 30          # من 32 — أقل من كده = ملف ناقص ماينزلش


def fetch(tk, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(API % tk, headers={'accept': 'application/json', 'user-agent': UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.loads(r.read().decode('utf-8'))
            d = j.get('data') or []
            if not d:
                return None
            x = d[-1]
            day = datetime.datetime.utcfromtimestamp(int(x['time'])).date().isoformat()
            px = x.get('ltp') if (x.get('ltp') or 0) > 0 else x.get('closePrice')
            if not (px and px > 0):
                return None
            return {'d': day, 'p': px, 'ch': x.get('percentageChange')}
        except Exception as e:
            last = e
    return None


def main():
    out = os.path.join(PD, 'live.json')
    if '--out' in sys.argv:
        out = sys.argv[sys.argv.index('--out') + 1]
    pj = json.load(open(os.path.join(PD, 'prices.json'), encoding='utf-8'))
    last_day = sorted(pj['days'])[-1]
    tks = sorted(pj['days'][last_day]['s'])
    now = datetime.datetime.now(CAIRO)
    today = now.date().isoformat()

    got, failed = {}, []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for tk, rec in zip(tks, ex.map(fetch, tks)):
            if rec and rec['d'] == today:
                got[tk] = rec
            else:
                failed.append(tk)
    if failed:
        print('ناقص %d سهماً: %s' % (len(failed), failed[:8]))
    if len(got) < MIN_OK:
        print('مرفوض: رجع %d من %d — live.json القديم بيفضل زي ما هو.' % (len(got), len(tks)))
        sys.exit(2)

    doc = {'asof': now.replace(microsecond=0).isoformat(),
           's': {tk: {'p': round(v['p'], 2), 'ch': round(v['ch'], 2) if v['ch'] is not None else 0.0}
                 for tk, v in sorted(got.items())}}
    js = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
    tmp = out + '.tmp'
    open(tmp, 'w', encoding='utf-8').write(js)
    os.replace(tmp, out)
    print('كتب %s — %d سهماً — asof %s' % (os.path.basename(out), len(doc['s']), doc['asof']))


if __name__ == '__main__':
    main()
