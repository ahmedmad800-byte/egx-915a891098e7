/* cmp_period_guard.js — the period-comparison gate for the 9M card and the growth figures.
   Run from the repo root:  node tests/cmp_period_guard.js
   No browser, no packages: it reads the gate straight out of index.html (between the two
   markers) and runs it against the real cmp9m2025.json / cmp9m2026.json plus synthetic cases.
   What it proves:
     1  every row of both comparatives carries period type, period end, filing date and source URL
     2  the gate refuses: annual vs interim, a period that is not the previous year, a different
        window length, overlapping windows, a known review/audit mismatch, a missing type
     3  the gate accepts the 32 real pairs, and AMOC pairs with the comparative printed in its
        2026 filing rather than the old July-year row it used to be compared with
     4  the old blind pairing is gone from the app (no pick(), cmpPair used in the score) */
const fs = require('fs'), path = require('path');
const ROOT = process.env.ROOT || path.resolve(__dirname, '..');
const DIR = path.join(ROOT, 'p', '7720a1c09b6aea13dc735626');
let fails = 0;
const ok = (n, c, g) => { console.log((c ? 'PASS  ' : 'FAIL  ') + n + (c ? '' : '   got: ' + JSON.stringify(g))); if (!c) fails++; };

const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const A = '/* ===== بوابة مقارنة الفترات: نفس النوع ومتجاورة ===== */';
const B = '/* ===== نهاية بوابة المقارنة ===== */';
const i0 = html.indexOf(A), i1 = html.indexOf(B);
ok('gate block present in index.html', i0 > 0 && i1 > i0, { i0, i1 });
const block = html.slice(i0 + A.length, i1);
const DMY = d => { const m = String(d || '').match(/^(\d{4})-(\d\d)-(\d\d)/); return m ? m[3] + '/' + m[2] + '/' + m[1] : String(d || ''); };
const gate = new Function('DMY', block + '\nreturn {cmpGuard,cmpPair,cmpMeta,isoAddMonths,isoDays};')(DMY);
const { cmpGuard, cmpPair, cmpMeta } = gate;

const c25 = JSON.parse(fs.readFileSync(path.join(DIR, 'cmp9m2025.json'), 'utf8'));
const c26 = JSON.parse(fs.readFileSync(path.join(DIR, 'cmp9m2026.json'), 'utf8'));
global.window = { CMP9M: c25, CMP9M26: c26 };

/* ---------- 1. metadata on every row ---------- */
const need = ['period_type', 'period_end', 'assurance', 'period_months'];
for (const [label, f] of [['9M-2025', c25], ['9M-2026', c26]]) {
  const miss = [];
  for (const r of f.rows) {
    for (const k of need) if (!(k in r)) miss.push(r.ticker + '.' + k);
    if (!('filing_date' in r)) miss.push(r.ticker + '.filing_date');
    if (!('primary_source_url' in r)) miss.push(r.ticker + '.primary_source_url');
    if (!/^\d{4}-\d\d-\d\d$/.test(r.period_end || '')) miss.push(r.ticker + '.period_end');
    if (!['interim', 'annual'].includes(r.period_type)) miss.push(r.ticker + '.period_type');
    if (!['audited', 'reviewed', 'unaudited', 'not_stated'].includes(r.assurance)) miss.push(r.ticker + '.assurance');
    if (r.filing_date && !/^\d{4}-\d\d-\d\d$/.test(r.filing_date)) miss.push(r.ticker + '.filing_date');
  }
  ok(label + ': every row carries type, period end, assurance, filing date, source (' + f.rows.length + ' rows)', miss.length === 0, miss.slice(0, 8));
}

/* ---------- 2. the gate refuses what it must ---------- */
const P = (o) => Object.assign({ ticker: 'X', period_label: 'p', period_start: '2026-01-01', period_end: '2026-09-30', period_type: 'interim', period_months: 9, assurance: 'not_stated' }, o);
const ref = (n, cur, prev) => { const g = cmpGuard(cur, prev); ok(n, g.ok === false, g); return g; };
const acc = (n, cur, prev) => { const g = cmpGuard(cur, prev); ok(n, g.ok === true, g); return g; };

ref('refuses annual against interim', P({ period_type: 'annual', period_start: '2025-10-01', period_end: '2026-09-30', period_months: 12 }), P({ period_end: '2025-09-30' }));
ref('refuses a prior period that is not the previous year', P({}), P({ period_start: '2024-07-01', period_end: '2025-03-31' }));
ref('refuses a different window length', P({}), P({ period_start: '2025-03-01', period_end: '2025-09-30', period_months: 7 }));
ref('refuses overlapping windows', P({ period_start: '2026-01-01', period_end: '2026-09-30' }), P({ period_start: '2025-06-01', period_end: '2026-06-30' }));
ref('refuses a known review/audit mismatch', P({ assurance: 'reviewed' }), P({ period_start: '2025-01-01', period_end: '2025-09-30', assurance: 'audited' }));
ref('refuses a missing period type', P({ period_type: null }), P({ period_start: '2025-01-01', period_end: '2025-09-30' }));
ref('refuses a missing current period', null, P({}));
ref('refuses a missing prior period', P({}), null);
acc('accepts the same type, adjacent, same length', P({}), P({ period_start: '2025-01-01', period_end: '2025-09-30' }));
acc('accepts a 30/31 day drift at the period end', P({ period_end: '2026-09-30' }), P({ period_start: '2025-01-01', period_end: '2025-09-29' }));
acc('accepts when review state is unknown on both sides', P({ assurance: 'not_stated' }), P({ period_start: '2025-01-01', period_end: '2025-09-30', assurance: 'not_stated' }));
acc('accepts a June-year pair', P({ period_start: '2025-07-01', period_end: '2026-03-31' }), P({ period_start: '2024-07-01', period_end: '2025-03-31' }));

/* ---------- 3. the real pairs ---------- */
const tickers = [...new Set(c26.rows.map(r => r.ticker))];
const refused = [], badComp = [];
for (const t of tickers) {
  const pr = cmpPair(t);
  if (!pr.ok) refused.push(t + ': ' + pr.why);
  if (t === 'AMOC') {
    ok('AMOC pairs with the comparative printed in the 2026 filing', !!pr.comp && pr.prev && pr.prev.period_start === '2025-01-01' && pr.prev.period_end === '2025-09-30', pr.prev && [pr.prev.period_label, pr.prev.period_start, pr.prev.period_end]);
    const old = c25.rows.find(r => r.ticker === 'AMOC');
    ok('AMOC: the old pairing (9M-2026 vs the Jul-2024/Mar-2025 row) is now refused', cmpGuard(pr.cur, old).ok === false, cmpGuard(pr.cur, old));
  }
}
ok('all ' + tickers.length + ' names pass the gate on the real data', refused.length === 0, refused);
const amocG = cmpPair('AMOC');
const g26 = amocG.cur && amocG.cur.net_income_attributable && amocG.cur.net_income_attributable.value;
const g25 = amocG.prev && amocG.prev.net_income_attributable && amocG.prev.net_income_attributable.value;
ok('AMOC growth is computed from two adjacent nine-month windows', g26 != null && g25 != null && amocG.prev.period_end === '2025-09-30', { g26, g25, prev: amocG.prev && amocG.prev.period_label });
ok('AMOC: the attributable line, not the total, is in the attributable field', g26 === 3411.1 && g25 === 1323.9 && amocG.cur.net_income_total === 3474.9 && amocG.prev.net_income_total === 1370, { g26, g25 });
const revG = amocG.cur.revenue.value / amocG.prev.revenue.value - 1;
ok('AMOC revenue growth is computable again on the adjacent pair (+41%)', Math.abs(revG - 0.4099) < 0.002, revG);
ok('AMOC carries a stated review state instead of not_stated', amocG.cur.assurance === 'unaudited' && amocG.prev.assurance === 'unaudited', [amocG.cur.assurance, amocG.prev.assurance]);
ok('AMOC pair is not flagged soft (both sides state the same review state)', cmpPair('AMOC').soft === false);

/* ---------- 4. the app uses the gate ---------- */
ok('the blind pick() pairing is gone from the app', !/const pick=rows=>/.test(html));
ok('the growth rows in addFund pair periods through cmpPair too', /const PR9=cmpPair\(tk\)/.test(html) && !/pk9/.test(html));
ok('the score pairs periods through cmpPair', /const PR=cmpPair\(t\)/.test(html));
ok('the 9M card pairs periods through cmpPair', /const PR=cmpPair\(tk\)/.test(html));
ok('the card shows the period metadata line', /cmpMeta\(r26,'الفترة الحالية'\)/.test(html));
ok('the card states when the review state is unrecorded', /حالة المراجعة \(مراجَعة\/مدققة\) مش مذكورة/.test(html));
const rendered = cmpMeta(amocG.prev, 'المقارنة');
ok('the metadata line renders the period, its end, the filing date and a source link', /9M-2025/.test(rendered) && /30\/09\/2025/.test(rendered) && /href="https?:/.test(rendered), rendered);

console.log(fails ? '\n' + fails + ' FAILED' : '\nall passed');
process.exit(fails ? 1 : 0);
