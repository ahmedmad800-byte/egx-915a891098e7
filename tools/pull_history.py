#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""سحب تاريخ الأسعار اليومي من مباشر (طلب بيانات الرسم) وحفظه في الريبو.

المصدر: https://www.mubasher.info/api/v1/tadawuly/companyPrices/chartData?symbol=<TICKER>
بيرجع JSON: status/message/data[]، وكل صف فيه time (unix)، open، highPrice، lowPrice،
closePrice، vwap، volume، turnover، previousClose، priceChange، percentageChange، numberOfTrades.
الطلب عام من غير تسجيل دخول (اتأكد 2026-12-09)، وبيغطي من 2019-01-02.

الاستخدام:
  python3 tools/pull_history.py --tickers CLHO,CIRA,ISPH,PHDC,SAUD
  python3 tools/pull_history.py --all
  python3 tools/pull_history.py --all --out p/7720a1c09b6aea13dc735626/hist_mubasher.json
"""
import json, io, os, sys, time, datetime, urllib.request, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
API = 'https://www.mubasher.info/api/v1/tadawuly/companyPrices/chartData?symbol=%s'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/158.0 Safari/537.36'
OUT = os.path.join(PD, 'hist_mubasher.json')


def fetch(tk, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(API % tk, headers={'accept': 'application/json', 'user-agent': UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.loads(r.read().decode('utf-8'))
            rows = j.get('data') or []
            return rows, None
        except Exception as e:
            last = '%s: %s' % (type(e).__name__, e)
            time.sleep(1.5 * (i + 1))
    return None, last


def day(ts):
    return datetime.datetime.utcfromtimestamp(int(ts)).date().isoformat()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tickers', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()

    if a.all or not a.tickers:
        pj = json.load(io.open(os.path.join(PD, 'prices.json'), encoding='utf-8'))
        last = sorted((pj.get('days') or {}).keys())[-1]
        tks = sorted(((pj['days'][last] or {}).get('s') or {}).keys())
    else:
        tks = [t.strip().upper() for t in a.tickers.split(',') if t.strip()]

    prev = {}
    if os.path.exists(a.out):
        try:
            prev = json.load(io.open(a.out, encoding='utf-8'))
        except Exception:
            prev = {}
    series = dict(prev.get('s') or {})
    meta = dict(prev.get('meta') or {})
    gaps = [g for g in (prev.get('gaps') or []) if g.get('ticker') not in tks]

    pulled = datetime.date.today().isoformat()
    for tk in tks:
        rows, err = fetch(tk)
        if err or not rows:
            gaps.append({'ticker': tk, 'reason': err or 'empty data array', 'checked': pulled})
            print('%-6s GAP  %s' % (tk, err or 'empty'))
            continue
        out = []
        for r in rows:
            try:
                out.append([day(r['time']), r.get('open'), r.get('highPrice'), r.get('lowPrice'),
                            r.get('closePrice'), r.get('volume')])
            except Exception:
                continue
        out.sort(key=lambda x: x[0])
        if not out:
            gaps.append({'ticker': tk, 'reason': 'no parsable rows', 'checked': pulled})
            print('%-6s GAP  no parsable rows' % tk)
            continue
        series[tk] = out
        meta[tk] = {'n': len(out), 'first': out[0][0], 'last': out[-1][0], 'pulled': pulled,
                    'years': round((datetime.date.fromisoformat(out[-1][0]) - datetime.date.fromisoformat(out[0][0])).days / 365.25, 2)}
        print('%-6s ok   %4d جلسة  %s → %s  (%.2f سنة)' % (tk, len(out), out[0][0], out[-1][0], meta[tk]['years']))

    doc = {
        'source': 'Mubasher — companyPrices/chartData (طلب بيانات رسم السهم)',
        'endpoint': API % '<TICKER>',
        'pulled': pulled,
        'auth': 'عام من غير تسجيل دخول (اتأكد 2026-12-09)',
        'fields': ['date', 'open', 'high', 'low', 'close', 'volume'],
        'note': 'الإغلاق هنا خام غير معدّل (مش معدّل للتوزيعات ولا لحقوق الاكتتاب). أي حساب مضاعف يستخدمه لازم ياخد ده في الحسبان.',
        's': series,
        'meta': meta,
        'gaps': gaps,
    }
    json.dump(doc, io.open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('saved', a.out, 'names', len(series), 'gaps', len(gaps))


if __name__ == '__main__':
    main()
