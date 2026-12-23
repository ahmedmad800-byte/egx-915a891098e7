# -*- coding: utf-8 -*-
"""كل وسم موجود في البيانات لازم يظهر على الشاشة، أو يكون في قايمة «غياب مقصود» بسببه.
الفحص بيقرأ DOM الشاشة الحقيقية (كروم) لكل سهم عنده وسم، مش الكود."""
import json, subprocess, sys, time, os, urllib.request

BASE = 'p/7720a1c09b6aea13dc735626'
PORT = 8898
TXT = {'non_recurring': 'فيه بند غير متكرر',
       'recurring_non_operating': 'بنود غير تشغيلية متكررة',
       'contradicted': 'متعارض مع المصدر'}
# وسم مقصود غيابه: الصف مرفوض فمش بيتعرض أصلاً
ABSENT = {'unverified': 'الصف مرفوض ومش بيتعرض — الغياب هو الصح'}

nr = json.load(open(os.path.join(BASE, 'non_recurring.json'), encoding='utf-8'))
want = {}
for key in nr.get('rows', {}):
    want.setdefault(key.split('|')[0], set()).add('non_recurring')
for tk in (nr.get('recurring_non_operating', {}).get('tickers') or {}):
    want.setdefault(tk, set()).add('recurring_non_operating')
for key in nr.get('contradicted', []):
    want.setdefault(key.split('|')[0], set()).add('contradicted')
unknown = {k: v for k, v in nr.items() if k not in ('rows', 'unverified', 'contradicted', 'recurring_non_operating', 'rule', 'at')}

srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails, passes = [], 0
try:
    for tk in sorted(want):
        out = subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox',
                              '--virtual-time-budget=7000', '--dump-dom',
                              'http://127.0.0.1:%d/index.html#/stock/%s/fin' % (PORT, tk)],
                             capture_output=True, text=True).stdout
        for tag in sorted(want[tk]):
            if tag in ABSENT:
                continue
            t = TXT.get(tag)
            if t is None:
                fails.append((tk, tag, 'وسم مالوش نص متوقع في التست — يتضاف أو يتشال'))
                continue
            if t in out:
                passes += 1
                print('PASS  %-6s %s' % (tk, tag))
            else:
                fails.append((tk, tag, 'الوسم مش ظاهر على الشاشة'))
                print('FAIL  %-6s %s — مش ظاهر' % (tk, tag))
finally:
    srv.terminate()

if unknown:
    fails.append(('-', str(list(unknown)), 'أقسام وسوم جديدة في البيانات مالهاش تعريف في التست'))
print('----- %d ناجح، %d فاشل' % (passes, len(fails)))
for f in fails:
    print('  ✗', f)
sys.exit(0 if not fails else 1)
