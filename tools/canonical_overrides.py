"""طبقة overrides على السلسلة الكانونية — قرار 2/1/2027 (أحمد، عبر main).

المشكلة: `quarterly_all.json` مولّد من CSV كانوني (`tools/adopt_canonical.py`)، فأي تصحيح
بالإيد على صف ربع بيتمسح أول ما السلسلة تتولد تاني.

الحل: التصحيحات الموثقة تعيش في ملف مستقل `p/<id>/canonical_overrides.json`، وبتتطبق **بعد**
إعادة بناء الصفوف من الـCSV. شرطان:
  ١. الـoverride يتطبق بس لو القيمة الجاية من الـCSV لسه هي القديمة (`expect_old`).
     لو الـCSV اتصلح، الـoverride بيتشال من نفسه — مش بيفضل شغال على قيمة محدثة.
  ٢. كل override ليه مصدره وتاريخه وسببه، وبيتطبع سطر لكل واحد عند التطبيق (عددهم معروف دايمًا).

الاستخدام (من داخل adopt_canonical.py قبل كتابة الملف):
    import canonical_overrides
    canonical_overrides.apply(out, BASE, log=print)
"""
import json, os

FILE = 'canonical_overrides.json'


def load(base):
    p = os.path.join(base, FILE)
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    return d.get('overrides', [])


def _get(row, path):
    cur = row
    for k in path.split('.'):
        if not isinstance(cur, dict) or k not in cur:
            return None, False
        cur = cur[k]
    return cur, True


def _set(row, path, value):
    parts = path.split('.')
    cur = row
    for k in parts[:-1]:
        cur = cur.setdefault(k, {})
    cur[parts[-1]] = value


def apply(out, base, log=print):
    """يطبق الـoverrides على `out` (نفس شكل quarterly_all.json). بيرجع (المطبق, المتشال)."""
    ovs = load(base)
    applied, dropped = [], []
    for o in ovs:
        t, pend = o.get('ticker'), o.get('period_end')
        rows = ((out.get(t) or {}).get('periods') or [])
        row = next((r for r in rows if str(r.get('period_end')) == str(pend)), None)
        if row is None:
            dropped.append((o, 'الصف مش موجود'))
            continue
        plan = []
        ok = True
        for path, spec in (o.get('sets') or {}).items():
            cur, exists = _get(row, path)
            if not exists:
                ok = False
                dropped.append((o, 'الحقل مش موجود: ' + path))
                break
            if cur != spec.get('expect_old'):
                ok = False
                dropped.append((o, 'الـCSV بقى فيه %r بدل %r في %s — الـoverride اتشال من نفسه'
                                % (cur, spec.get('expect_old'), path)))
                break
            plan.append((path, spec.get('value')))
        if not ok:
            continue
        for path, val in plan:
            _set(row, path, val)
        if o.get('row_note'):
            row['row_note'] = o['row_note']
        if o.get('source'):
            for path in (o.get('sets') or {}):
                if path.endswith('.value') and path.startswith('key_items.'):
                    _set(row, path.rsplit('.', 1)[0] + '.source', o['source'])
        applied.append(o)

    log('canonical_overrides: %d مطبق · %d متشال · الملف %s'
        % (len(applied), len(dropped), os.path.join(base, FILE)))
    for o in applied:
        log('  + %s %s — %s' % (o.get('ticker'), o.get('period_end'), o.get('reason', '')[:90]))
    for o, why in dropped:
        log('  - %s %s — %s' % (o.get('ticker'), o.get('period_end'), why))
    return applied, dropped
