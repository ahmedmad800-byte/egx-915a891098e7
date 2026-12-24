/* stop_ladder_governs.js — Muse/Ahmed 24/12: the ladder governs the stop of every stock with a live decision.
   Strongest rank by bounce count below the price, ties to the nearer; no rank at all -> fifth tier (lowest close
   of the last 126 sessions). A suspended decision shows everything and keeps its stop; only the decision word
   says «موقوف».
   Run: node tests/stop_ladder_governs.js */
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
const m=html.match(/function stopCalc\(tk,planArg\)\{[\s\S]*?\n\/\/ القاعدة \(أحمد، 8 ديسمبر 2026\)/);
t('1 stopCalc found',!!m);
const src=m[0].replace(/\n\/\/ القاعدة \(أحمد، 8 ديسمبر 2026\)$/,'');
global.isN=v=>typeof v==='number'&&isFinite(v);
global.DMY=d=>String(d).split('-').reverse().join('/');
global.px=()=>100;
global.position=()=>({q:10});
global.S={hist:{ADIB:[{d:'2026-12-23',c:90}],ORAS:[{d:'2026-12-23',c:90}]}};
global.ST={ADIB:{tc:{ser:{}}},ORAS:{tc:{ser:{}}},X:{tc:{ser:{}}}};
global.DATABLOCK={ORAS:{why:'x'}};
global.ladder=(ser,pr)=>({S:[{lv:95,n:3,age:5},{lv:92,n:5,age:200},{lv:88,n:5,age:20}],R:[]});
eval(src);
const a=stopCalc('ADIB');
t('2 strongest rank by bounces governs',a.v===92,a.v);
t('3 a tie goes to the nearer rank',a.v===92&&a.n===5);
t('4 the stop carries its bounce count and age',a.n===5&&a.age===200,a.age);
t('5 the stop is flagged as a ladder rank',a.lad===true);
t('6 owned is reported (the ledger needs it)',a.owned===true,a.owned);
global.ladder=(ser,pr)=>({S:[{lv:120,n:9}],R:[]});
const t5=stopCalc('ADIB');
t('7 a rank above the price is never the stop',t5.v!==120,t5.v);
t('8 with no rank below the price the fifth tier applies',t5.t5===true&&t5.v===90,t5.v);
global.S.hist.ADIB=[];
const none=stopCalc('ADIB');
t('9 no rank and no bar means no stop, not a zero',none.v===null,none.v);
global.S.hist.ADIB=[{d:'2026-12-23',c:90}];
const susp=stopCalc('ORAS');
t('10 a suspended stock keeps its stop (Ahmed 24/12)',susp.v!==null,susp.v);
t('11 a suspended stock is not blanked',!susp.blocked,susp.blocked);
t('12 the supportStop rule no longer appears in stopCalc',src.indexOf('supportStop')<0);
t('13 stopFor no longer lets a stored level govern',html.indexOf('useStored=false,v0=c.v')>0);
console.log('----- '+(pass+fail)+' total . '+pass+' pass . '+fail+' fail');
if(fail)process.exitCode=1;
