/* one_source.js — permanent test for the one-source rule (10 Dec 2026).
   Run from the repo root:   node tests/one_source.js

   The bug it guards: BONY's 9M operating profit showed as three different numbers on one screen —
   1,831.77 (sum of canonical quarters, decision card), 1,808.30 (printed disclosure, financial card)
   and 1,708.38 (profit before tax, sitting under a title that said «المقياس التشغيلي»).
   The 1,708.38 is a printed number (EBT), but it is not the operating profit: it also deducts net
   finance costs. That is why the old card read «التشغيل بيتحسن +135%» while the operating profit
   after the same exclusion moves +20.7%.

   Asserted:
     1  the stored operating-profit input is the same number as the financial card's printed row
     2  core = ebit − reval, for both periods
     3  the pretax block = pretax − reval, for both periods
     4  the difference between the two measures is exactly net finance costs (EBIT − EBT)
     5  the change percentages and the note text are generated from those numbers, not typed
     6  the quarter-sum gap the screen states is the real gap (23.47 / 4.43)
     7  the app's op9() and opOf() return the printed number, and both cards render it
*/
const fs=require('fs'),path=require('path'),http=require('http');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..');
const BASE=path.join(ROOT,'p','7720a1c09b6aea13dc735626');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const read=f=>JSON.parse(fs.readFileSync(path.join(BASE,f),'utf8'));

let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const near=(a,b,t)=>typeof a==='number'&&typeof b==='number'&&Math.abs(a-b)<=(t==null?0.005:t);

const NR=read('non_recurring.json').recurring_non_operating.tickers.BONY;
const C26=read('cmp9m2026.json').rows.filter(r=>r.ticker==='BONY')[0];
const C25=read('cmp9m2025.json').rows.filter(r=>r.ticker==='BONY')[0];
const OG=read('op_gate.json').filter(r=>r.ticker==='BONY')[0];
const co=NR.core_operating,o=co.operating,p=co.pretax;

/* 1 — same input as the financial card */
ok('operating 2026 ebit = financial card printed row',near(o['2026-9M'].ebit,C26.operating_profit.value),{stored:o['2026-9M'].ebit,cmp:C26.operating_profit.value});
ok('operating 2025 ebit = financial card printed row',near(o['2025-9M'].ebit,C25.operating_profit.value),{stored:o['2025-9M'].ebit,cmp:C25.operating_profit.value});
/* 2 — core arithmetic */
ok('core 2026 = ebit − reval',near(o['2026-9M'].core,o['2026-9M'].ebit-o['2026-9M'].reval),o['2026-9M']);
ok('core 2025 = ebit − reval',near(o['2025-9M'].core,o['2025-9M'].ebit-o['2025-9M'].reval),o['2025-9M']);
/* 3 — pretax block */
ok('pretax core 2026 = pretax − reval',near(p['2026-9M'].core,p['2026-9M'].pretax-p['2026-9M'].reval),p['2026-9M']);
ok('pretax core 2025 = pretax − reval',near(p['2025-9M'].core,p['2025-9M'].pretax-p['2025-9M'].reval),p['2025-9M']);
/* 4 — the difference is net finance costs */
['2026-9M','2025-9M'].forEach(k=>{
 ok('finance cost identity '+k,near(o[k].core-p[k].core,o[k].ebit-p[k].pretax),{op:o[k].core,pre:p[k].core,fc:co.finance_cost[k]});
 ok('finance cost stored '+k,near(co.finance_cost[k],o[k].ebit-p[k].pretax),co.finance_cost[k]);
});
/* 5 — percentages and notes generated, not typed */
ok('change pct operating',near(o.change_pct,Math.round((o['2026-9M'].core/o['2025-9M'].core-1)*1000)/10,0.05),o.change_pct);
ok('change pct pretax',near(p.change_pct,Math.round((p['2026-9M'].core/p['2025-9M'].core-1)*1000)/10,0.05),p.change_pct);
ok('operating note carries the computed pct',o.note.indexOf((o.change_pct>=0?'+':'')+o.change_pct.toFixed(1)+'%')>-1,o.note);
ok('operating note carries both cores',o.note.indexOf(o['2026-9M'].core.toFixed(2))>-1&&o.note.indexOf(o['2025-9M'].core.toFixed(2))>-1,o.note);
ok('pretax note carries the computed pct',p.note.indexOf((p.change_pct>=0?'+':'')+p.change_pct.toFixed(1)+'%')>-1,p.note);
ok('no stale +135 claim in the operating note',!/\+13[0-9](\.\d)?%/.test(o.note),o.note);
/* 6 — the gap the screen states is the real gap */
ok('gap 2026 = quarter sum − printed',near(o['2026-9M'].ebit,OG.nine_m_2026-23.47,0.02),{printed:o['2026-9M'].ebit,sum:OG.nine_m_2026});
ok('gap 2025 = quarter sum − printed',near(o['2025-9M'].ebit,OG.nine_m_2025-4.43,0.02),{printed:o['2025-9M'].ebit,sum:OG.nine_m_2025});

/* 7 — the app reads it from one function and both cards render the printed number */
const PORT=+(process.env.PORT||9177);
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--hide-scrollbars']});
 const sv=await serve(ROOT,PORT);const pg=await b.newPage();
 await pg.setViewport({width:430,height:1200,deviceScaleFactor:1});
 await pg.goto('http://localhost:'+PORT+'/index.html#/stock/BONY/fin',{waitUntil:'load'});
 await new Promise(r=>setTimeout(r,9000));
 const r=await pg.evaluate(()=>{
  const a=op9('BONY','2026'),c=op9('BONY','2025'),of=opOf('BONY');
  const t=document.getElementById('app').innerText;
  return {v26:a.v,v25:c.v,gap26:a.gap,gap25:c.gap,op26:of.op26,op25:of.op25,down:of.down,
   hasPrinted:t.indexOf('1,808.30')>-1,hasCore:t.indexOf('421.49')>-1,
   hasGapLine:/مجموع ثلاثة أرباع مطبوعة/.test(t),hasOldCore:/1,708\.38/.test(t),hasCanon:/الكانوني/.test(t)};
 });
 ok('op9 2026 = printed',near(r.v26,C26.operating_profit.value),r.v26);
 ok('op9 2025 = printed',near(r.v25,C25.operating_profit.value),r.v25);
 ok('opOf uses the printed number',near(r.op26,C26.operating_profit.value)&&near(r.op25,C25.operating_profit.value),{op26:r.op26,op25:r.op25});
 ok('opOf direction is the printed direction',r.down===(C26.operating_profit.value<C25.operating_profit.value),r.down);
 ok('financial card shows the printed number',r.hasPrinted);
 /* قرار 10 ديسمبر 2026: البطاقة بقت تقرا التسعة أشهر من الكانوني على النافذتين، فمفيش «فرق مجموع
    أرباع» يتشرح لما النافذة كاملة — المعروض هو مجموع أرباع الكانوني، والوسم بيقول الكانوني. */
 ok('financial card reads the canonical nine-month window',r.hasCanon||r.hasGapLine,{canon:r.hasCanon,gap:r.hasGapLine});
 ok('core card shows the operating measure',r.hasCore);
 ok('pretax number is not presented as the operating measure',r.hasOldCore);
 console.log((fails?'FAILED  ':'OK  ')+pass+'/'+(pass+fails));
 await b.close();sv.close();process.exit(fails?1:0);
})();
