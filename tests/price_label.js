/* price_label.js — لافتة السعر تحت السعر في الكارت: مواصفة 23 ديسمبر 2026.
   سعر لحظي وقت وجوده · «عن آخر جلسة» بس لما السعر = إغلاق آخر شمعة · غير كده سعر مخزّن بتاريخ آخر جلسة.
   Run: node tests/price_label.js */
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const m=html.match(/function pxLabel\(tk,price\)\{[\s\S]*?\n\/\* ====== حسابات/);
if(!m){console.error('pxLabel not found');process.exit(1)}
const src=m[0].replace(/\n\/\* ====== حسابات$/,'');
global.isN=v=>typeof v==='number'&&isFinite(v);
global.L=v=>v;
global.DMY=d=>String(d).split('-').reverse().join('/');
LIVE=undefined;
global.S={hist:{FAIT:[{d:'2026-12-23',c:46.82}],JUFO:[{d:'2026-12-21',c:19.71},{d:'2026-12-23',c:20}]}};
eval(src);
let pass=0,fail=0;
const t=(n,got,want)=>{if(got===want){pass++}else{fail++;console.log('FAIL '+n+'  got: '+JSON.stringify(got)+'  want: '+JSON.stringify(want))}};
// 1) سعر لحظي
LIVE={t:'2026-12-23T13:01:00+02:00',s:{FAIT:47}};
const _lv=pxLabel('FAIT',47);
t('live price wins',/^سعر لحظي 13:01 · عمره /.test(_lv)&&/دقيق/.test(_lv),true);
// 1b) live quote from an older session than the last bar falls back to the stored wording
LIVE={t:'2026-12-21T13:01:00+02:00',s:{JUFO:20.5}};
t('live tick older than the last bar is not live',pxLabel('JUFO',20.5),'سعر مخزّن — آخر جلسة 23/12/2026');
// 1c) stale state comes from the app threshold, not a new one
LIVE={t:'2026-12-23T13:01:00+02:00',s:{FAIT:47}};global.CF={P:{priceLag:3}};global.getRC=()=>({FAIT:{priceAge:5}});
const _s=pxLabel('FAIT',47);t('stale state visible on the label',/\u0642\u062f\u064a\u0645/.test(_s),true);
global.getRC=()=>({FAIT:{priceAge:1}});
const _s2=pxLabel('FAIT',47);t('fresh quote is not marked stale',/\u0642\u062f\u064a\u0645/.test(_s2),false);
// 1c-2) the card names the state and the threshold it is judged against (the app's own P.priceLag)
global.getRC=()=>({FAIT:{priceAge:5}});
const _st1=pxLabel('FAIT',47);
t('stale names the threshold',/العتبة[\s\u00A0]+3[\s\u00A0]+جلسات/.test(_st1),true);
t('stale shows the bar age',/آخر[\s\u00A0]+شمعة[\s\u00A0]+5[\s\u00A0]+جلسات/.test(_st1),true);
t('fresh names the state and the threshold',/الأسعار[\s\u00A0]+حديثة[\s\u00A0]+\(العتبة[\s\u00A0]+3[\s\u00A0]+جلسات\)/.test(_s2),true);
// 1d) the threshold is the app's setting, not a second constant
global.CF={P:{priceLag:5}};global.getRC=()=>({FAIT:{priceAge:5}});
t('at the threshold is fresh',/الأسعار حديثة/.test(pxLabel('FAIT',47)),true);
global.getRC=()=>({FAIT:{priceAge:6}});
t('one past the threshold is stale',/الأسعار قديمة/.test(pxLabel('FAIT',47)),true);
global.CF={P:{priceLag:7}};global.getRC=()=>({FAIT:{priceAge:6}});
t('raised threshold makes the same age fresh',/الأسعار[\s\u00A0]+حديثة[\s\u00A0]+\(العتبة[\s\u00A0]+7[\s\u00A0]+جلسات\)/.test(pxLabel('FAIT',47)),true);
// 1e) sessions plural
global.CF={P:{priceLag:3}};global.getRC=()=>({FAIT:{priceAge:12}});
t('12 sessions plural',/آخر[\s\u00A0]+شمعة[\s\u00A0]+12[\s\u00A0]+جلسة/.test(pxLabel('FAIT',47)),true);
// 1f) unknown age: neutral wording, no invented state
global.getRC=()=>({FAIT:{}});
const _un=pxLabel('FAIT',47);
t('unknown age is neutral',/حالة الأسعار: غير متاح/.test(_un)&&!/قديمة/.test(_un),true);
global.getRC=()=>({FAIT:{priceAge:1}});
// 2) السعر = إغلاق آخر شمعة
LIVE=undefined;
t('equals last close',pxLabel('FAIT',46.82),'عن آخر جلسة');
t('equals last close (int)',pxLabel('JUFO',20),'عن آخر جلسة');
// 3) سعر مخزّن ≠ الإغلاق
t('stored differs',pxLabel('FAIT',47.09),'سعر مخزّن — آخر جلسة 23/12/2026');
// 4) سعر لحظي صفر على السهم → مش لحظي
LIVE={t:'2026-12-23T13:01:00+02:00',s:{FAIT:0}};
t('zero live falls through',pxLabel('FAIT',46.82),'عن آخر جلسة');
LIVE=undefined;
// 5) مفيش سلسلة
global.S.hist.EMPTY=[];
t('no hist',pxLabel('EMPTY',12.3),'سعر مخزّن');
// 6) استثناء جوّه الدالة → الافتراضي
global.S=null;
t('throw falls back',pxLabel('FAIT',1),'عن آخر جلسة');
console.log('----- '+(pass+fail)+' إجمالي · '+pass+' ناجح · '+fail+' فاشل');
if(fail)process.exitCode=1;
