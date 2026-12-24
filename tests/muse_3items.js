/* muse_3items.js - Muse's items 1, 3 and 4 (22 Dec 2026), measured 24 Dec 2026.
   Item 1 (MFPC suspended fair value entering the decision) is the fix.
   Items 3 (ADIB range wording) and 4 (empty portfolio) are regression locks: both
   already read correctly on the published build and must not come back.
   Run: node tests/muse_3items.js */
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const sw=fs.readFileSync(path.join(root,'sw.js'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
const has=s=>html.indexOf(s)>-1;

/* ---- item 1: a suspended fair value must not enter the decision ---- */
t('1 fvSus is declared from the same inputs as fvSuspended',
  has("const fvSus=!!(_df&&_df.state==='ok'&&_df.flag);"));  /* 24/12: دراسة الدمج مش سبب لوقف القيمة (قرار أحمد 12:13) */
t('2 fvSus is published on the row so the cards can read it',
  has('out[t]={size:_SZ,fvSus:fvSus,'));
t('3 target falls back to the technical level when the value is suspended',
  has('target:blocked?null:((isN(v.displayValue)&&!fvSus)?v.displayValue:r.AP)'));
t('4 the confidence score gives no credit for a suspended value',
  has('if(fvSus)pts.push(') && has('else if(isN(v.displayValue)){q+=12;') && html.indexOf('if(isN(v.displayValue)){q+=12;')===html.indexOf('else if(isN(v.displayValue)){q+=12;')+5);
t('5 the score says why it gave no credit',
  has('fvSus') && has('\u0627\u0644\u0642\u064a\u0645\u0629 \u0627\u0644\u0639\u0627\u062f\u0644\u0629 \u0645\u0648\u0642\u0648\u0641\u0629 \u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0627\u0644\u064a\u0629 \u2014 \u0645\u0634 \u062f\u0627\u062e\u0644\u0629 \u0641\u064a \u0627\u0644\u062f\u0631\u062c\u0629'));
t('6 the card fair-value range is dropped when suspended',
  has('s.fv=(isN(x.val.displayValue)&&!x.fvSus)?'));
t('7 the value discount condition is dropped when suspended',
  has('&&pr>0&&!x.fvSus){const mos='));
t('8 the value band is dropped when suspended',
  has('x.val.displayValue>0&&!x.fvSus)?x.val.displayValue:null'));
t('9 the gates card discount is dropped when suspended',
  has('const mos=(x0.val&&isN(x0.val.displayValue)&&!x0.fvSus)?'));
t('10 the band names the suspension instead of a range',
  has('const vTxt=x.fvSus?L('));

/* ---- item 3: no range claim without a range (Muse: ADIB said inside while above) ---- */
t('11 the fair-value card never claims a range with empty bounds',
  has("(isN(s.fv.c)&&isN(s.fv.o))?(price>s.fv.o?"));
const _bd=html.slice(html.indexOf('z.d<0'),html.indexOf('z.d<0')+220);
t('12 the timing band is directional, never a bare inside claim', /\u0641\u0648\u0642/.test(_bd) && /\u062a\u062d\u062a/.test(_bd));
t('13 the old inside-the-timing-range wording is gone', !has('\u062c\u0648\u0647 \u0646\u0637\u0627\u0642 \u0627\u0644\u062a\u0648\u0642\u064a\u062a'));

/* ---- item 4: an empty portfolio is not a failed condition ---- */
t('14 weight, sector, cash and size conditions become noport',
  has("state:nop?'noport'"));
t('15 noport covers conditions 8, 9, 10 and 12',
  has('const nop=(i>=8&&i<=10||i===12)&&noPortfolio();'));
t('16 the empty portfolio says so in words',
  has('\u0644\u0633\u0647 \u0645\u0641\u064a\u0634 \u0645\u062d\u0641\u0638\u0629'));

/* ---- item 7: a live quote must carry its age ---- */
const _pl=html.slice(html.indexOf('function pxLabel'),html.indexOf('function pxLabel')+2000);
t('18 the live label appends the quote age', /\u0639\u0645\u0631\u0647 /.test(_pl));
t('19 the age is read from the same tick stamp and the stale state uses the app threshold', /LIVE\.t/.test(_pl) && /P\.priceLag/.test(_pl));
t('20 the age is computed in minutes from Date.parse', /Date\.parse\(t\)/.test(_pl) && /60000/.test(_pl));
t('17 sw version 181', /const V='181',/.test(sw), (sw.match(/const V='(\d+)'/)||[])[1]);
console.log('----- '+(pass+fail)+' total . '+pass+' pass . '+fail+' fail');
if(fail)process.exitCode=1;
