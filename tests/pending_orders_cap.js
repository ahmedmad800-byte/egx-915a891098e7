/* pending_orders_cap.js — أوامر الشراء المعلقة تستهلك غرفة سقف السهم والقطاع والكاش.
   Run: node tests/pending_orders_cap.js */
const fs=require('fs');
const html=fs.readFileSync(require('path').join(__dirname,'..','index.html'),'utf8');
const grab=re=>{const m=html.match(re);if(!m){console.error('not found',re);process.exit(1)}return m[0]};
// stubs
global.cfg=()=>({commFixed:0,commPct:0,stampBuy:0});
global.ST={AAA:{sector:'S1'},BBB:{sector:'S1'},CCC:{sector:'S2'}};
global.S={orders:[
 {tk:'AAA',side:'شراء',qty:100,price:10},   // 1000
 {tk:'BBB',side:'شراء',qty:50,price:10},    // 500 same sector
 {tk:'AAA',side:'بيع',qty:1000,price:10},   // sell: must not open room
 {tk:'CCC',side:'شراء',qty:10,price:10}]};  // other sector
eval(grab(/function buyCosts\(gross\)\{[^\n]*\}/));
eval(grab(/function pendBuyCost\(o\)\{[^\n]*\}/));
eval(grab(/function pendBuyFor\(tk\)\{[^\n]*\}/));
eval(grab(/function pendBuySector\(sec\)\{[^\n]*\}/));
eval(grab(/function pendBuyAll\(\)\{[^\n]*\}/));
global.CF={P:{secCap:0.40,sectorAlert:0.35,reserve:0,mSize:0.6,entrySmall:0.5,midSize:0.7,ladder:3,minTrade:1000,r1:0.3,r2:0.3,r3:0.4}};
global.isN=v=>typeof v==='number'&&isFinite(v);
eval(grab(/function sizeChain\(V,o\)\{[\s\S]*?\n\}/));
const assert=(n,c)=>{console.log((c?'PASS ':'FAIL ')+n);if(!c)process.exitCode=1};
assert('pendBuyFor AAA = 1000 (sell ignored)',pendBuyFor('AAA')===1000);
assert('pendBuySector S1 = 1500',pendBuySector('S1')===1500);
assert('pendBuyAll = 1600',pendBuyAll()===1600);
// fees consume room
global.cfg=()=>({commFixed:5,commPct:1,stampBuy:0.5});
assert('fees included: 1000+5+10+5=1020',pendBuyCost({qty:100,price:10})===1020);
global.cfg=()=>({commFixed:0,commPct:0,stampBuy:0});
// boundary: V=10000, cap 25% => 2500. pos 1500 + pending 1000 = at cap => room 0
let s=sizeChain(10000,{cap:0.25,pos:1500+pendBuyFor('AAA'),secVal:1500+pendBuySector('S1'),cashFree:5000});
assert('at cap exactly: capRoom 0',s.capRoom===0&&s.room===0);
// one share over: pending 1010
S.orders[0].qty=101;
s=sizeChain(10000,{cap:0.25,pos:1500+pendBuyFor('AAA'),secVal:1500+pendBuySector('S1'),cashFree:5000});
assert('over cap by one share: capRoom 0',s.capRoom===0);
S.orders[0].qty=100;
// sector: positions 2500 + pending sector 1500 = 4000 = 40% => secRoom 0, alert+block
s=sizeChain(10000,{cap:0.25,pos:0,secVal:2500+pendBuySector('S1'),cashFree:5000});
assert('sector at 40% with pending: secRoom 0, block',s.secRoom===0&&s.secBlock===true&&s.secAlert===true);
// sector at 35%: 2000+1500=3500 => alert, room 500
s=sizeChain(10000,{cap:0.25,pos:0,secVal:2000+pendBuySector('S1'),cashFree:5000});
assert('sector at 35%: alert, secRoom 500',s.secAlert===true&&s.secBlock===false&&s.secRoom===500);
// without pending room would be larger (regression guard)
const sOld=sizeChain(10000,{cap:0.25,pos:1500,secVal:1500,cashFree:5000});
assert('old behaviour room 1000 > new room 0',sOld.room===1000);
// wiring checks in source
assert('calcAll secVal includes pending',/secVal\[m\.sector\]=\(secVal\[m\.sector\]\|\|0\)\+q\*d\+pendBuyFor\(t\)/.test(html));
assert('size pos includes pending',/pos:r\.Lmv\+\(r\.pendBuy\|\|0\)/.test(html));
assert('allocPlan held includes pending',/pendBuyFor\(c\.t\)/.test(html));
assert('allocSize room includes pending',/\+pendBuyFor\(t\)/.test(html));
assert('reinf gate includes pending',/pendBuySector\(ST\[tk\]\.sector\)/.test(html));
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).filter(x=>x.length>1000);
scripts.forEach(x=>{new Function(x)});
console.log('inline scripts syntax ok:',scripts.length);
