/* sync_price_remerge.js — استبدال الحالة (مزامنة/استرجاع/استيراد) لا يمسح جلسات أحدث.
   Run: node tests/sync_price_remerge.js */
const fs=require('fs');
const html=fs.readFileSync(require('path').join(__dirname,'..','index.html'),'utf8');
const m=html.match(/function adoptState\(ns\)\{[\s\S]*?\n\}\n\/\* بيرجّع/);
if(!m){console.error('adoptState not found');process.exit(1)}
let src=m[0].replace(/\n\/\* بيرجّع$/,'');
// stubs
global.DEFAULTS=()=>({settings:{},lots:[],cash:[],prices:{}});
global.RCdirty=0;global.RC={};global.RCkey='x';
let lpCalls=0;
global.loadPrices=async()=>{lpCalls++};
global.applyIdxH=()=>{};
global.applyHist=()=>{Object.entries(S.hist).forEach(([t,a])=>{if(a.length)S.prices[t]=a[a.length-1].c})};
eval(src);
// current state: merged prices to 23/12
global.S={lots:[{tk:'ADIB'}],prices:{JUFO:20,RACC:8.14},hist:{JUFO:[{d:'2026-12-21',c:19.71},{d:'2026-12-22',c:19.9},{d:'2026-12-23',c:20}],RACC:[{d:'2026-12-21',c:7.89},{d:'2026-12-23',c:8.14}]},idxH:{EGX30:{'2026-12-23':50806.14}},ohlc:{JUFO:{d:'2026-12-23',c:20}}};
// incoming sync state: stale hist to 21/12, stale prices, remote manual correction same date JUFO 19.75
adoptState({lots:[{tk:'JUFO'}],settings:{},prices:{JUFO:19.75,RACC:8},hist:{JUFO:[{d:'2026-12-21',c:19.75}],RACC:[{d:'2026-12-21',c:7.89}]},idxH:{EGX30:{'2026-12-21':50000}},ohlc:{JUFO:{d:'2026-12-21',c:19.75}}});
const assert=(n,c)=>{console.log((c?'PASS ':'FAIL ')+n);if(!c)process.exitCode=1};
assert('lots from incoming',S.lots[0].tk==='JUFO');
assert('JUFO hist extends to 23/12',S.hist.JUFO.at(-1).d==='2026-12-23'&&S.hist.JUFO.at(-1).c===20);
assert('JUFO same-date remote row kept',S.hist.JUFO.find(r=>r.d==='2026-12-21').c===19.75);
assert('RACC price recomputed 8.14',S.prices.RACC===8.14);
assert('JUFO price 20',S.prices.JUFO===20);
assert('idxH newer kept',S.idxH.EGX30['2026-12-23']===50806.14&&S.idxH.EGX30['2026-12-21']===50000);
assert('ohlc newer kept',S.ohlc.JUFO.d==='2026-12-23');
assert('loadPrices re-merge called',lpCalls===1);
// syntax check whole inline scripts
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).filter(x=>x.length>1000);
scripts.forEach((s,i)=>{new Function(s.replace(/^\s*\/\*[\s\S]*?\*\//,''));});
console.log('inline scripts syntax ok:',scripts.length);
