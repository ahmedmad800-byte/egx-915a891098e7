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
LIVE={t:'2026-12-23T13:01:00+02:00',s:{FAIT:47}};global.P={priceLag:3};global.getRC=()=>({FAIT:{priceAge:5}});
const _s=pxLabel('FAIT',47);t('stale state visible on the label',/\u0642\u062f\u064a\u0645/.test(_s),true);
global.getRC=()=>({FAIT:{priceAge:1}});
const _s2=pxLabel('FAIT',47);t('fresh quote is not marked stale',/\u0642\u062f\u064a\u0645/.test(_s2),false);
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
