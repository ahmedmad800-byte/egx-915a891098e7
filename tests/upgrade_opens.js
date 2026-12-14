/* upgrade_opens.js — permanent upgrade test for the withdrawn-open migration (openWithdraw2).
   Run from the repo root:   node tests/upgrade_opens.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   How it works: it loads the real build on an empty profile (the app builds its own ~430-row history),
   seeds a poisoned profile the way sw56/57 left it, clears the migration flags, saves, and then loads the
   build again on that same profile — the real upgrade path. Four cases in one profile, asserted separately:
     A  withdrawn feed open : POUL 2026-12-03, history row + session record with matching date/high/volume, open = 7.01 (feed value) -> must be masked
     B  manual open, no mark: JUFO 2026-12-02, open = 20.61 (the withdrawn feed value for that day was 22.16)                                     -> must stay visible
     C  real historical open: POUL 2026-11-26 row from the app's own history, outside the withdrawal window                                      -> must stay untouched
     D  marked manual open  : MFPC 2026-12-03, open = 40.55 (equals the feed value) but man:1                                                     -> must stay visible
   Also asserts: the masked original is kept for audit (row + S.mig.audit), only case A changed, lots/cash/prices/nextId/settings are untouched,
   the rendered readout hides A's open and shows B's, and a second load changes nothing. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),KEY='egx_real_v1',PORT=+(process.env.PORT||9101);
let fails=0;
const ok=(n,c,g)=>{console.log((c?'PASS  ':'FAIL  ')+n+(c?'':'   got: '+JSON.stringify(g)));if(!c)fails++};
const eq=(n,a,b)=>ok(n,JSON.stringify(a)===JSON.stringify(b),{got:a,want:b});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript'});res.end(d)}})}).listen(port,()=>r(s))})}
const LOTS=[{id:1,tk:'JUFO',date:'2026-11-08',qty:100,price:22.0,rem:100,fee:4.77},{id:2,tk:'ADIB',date:'2026-11-12',qty:20,price:47.55,rem:20,fee:4.77}];
/* ملاحظة 13 ديسمبر 2026: دفعة الاختبار بقت JUFO عشان ما تتعارضش مع أي هجرة خاصة بسهم بعينه. */
const CASH=[{date:'2026-11-04',type:'إيداع',amt:9153.55}];
const SETTINGS={commFixed:3.63,commPct:0.13,stampBuy:0.05,stampSell:0.05,stampSame:0.025,divTax:5,lockSessions:2,reinforcePct:5,partialPct:10,capStock:35,capSector:40,holidays:[]};
const A={d:'2026-12-03',c:6.92,o:7.01,h:7.02,l:6.90,v:5909790};
const B={d:'2026-12-02',c:21.83,o:20.61,h:22.50,l:21.71,v:1184995};
const D={d:'2026-12-03',c:38.55,o:40.55,h:40.70,l:38.41,v:13234434,man:1};
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);
 const p=await b.newPage();
 const PAGEERR=[];p.on('pageerror',e=>PAGEERR.push(String(e).slice(0,200)));
 await p.setViewport({width:360,height:900,deviceScaleFactor:2});
 let NAVN=0;const nav=async(h,ms)=>{await p.goto('http://localhost:'+PORT+'/index.html?n='+(++NAVN)+h);await sleep(ms||3000)};
 await nav('#/home');
 /* seed the poisoned profile on the app's own history, then clear the migration flags */
 const seeded=await p.evaluate((lots,cash,settings,A,B,D)=>{
   S.lots=lots;S.cash=cash;S.settings=settings;S.nextId=3;S.mig={};
   const put=(t,row)=>{const a=(S.hist[t]||[]).filter(x=>x.d!==row.d);a.push(row);a.sort((x,y)=>x.d<y.d?-1:1);S.hist[t]=a};
   put('POUL',A);put('JUFO',B);put('MFPC',D);
   S.ohlc=S.ohlc||{};
   S.ohlc.POUL={d:A.d,c:A.c,o:A.o,h:A.h,l:A.l,v:A.v};
   S.ohlc.JUFO={d:B.d,c:B.c,o:B.o,h:B.h,l:B.l,v:B.v};
   S.ohlc.MFPC={d:D.d,c:D.c,o:D.o,h:D.h,l:D.l,v:D.v,man:1};
   save();
   const rowC=(S.hist.POUL||[]).find(x=>x.d==='2026-11-26');
   return {rowC:JSON.parse(JSON.stringify(rowC)),lots:JSON.parse(JSON.stringify(S.lots)),cash:JSON.parse(JSON.stringify(S.cash)),
     nextId:S.nextId,settings:JSON.parse(JSON.stringify(S.settings)),prices:JSON.parse(JSON.stringify(S.prices)),
     nHist:Object.keys(S.hist).reduce((n,t)=>n+S.hist[t].length,0)}},LOTS,CASH,SETTINGS,A,B,D);
 ok('seed has a real 11-26 row to watch (case C)',!!seeded.rowC&&seeded.rowC.o>0,seeded.rowC);
 /* the real upgrade: same profile, fresh document load */
 await nav('#/home');
 const st=async()=>JSON.parse(await p.evaluate(k=>localStorage.getItem(k),KEY));
 let s1=await st();
 const row=(s,t,d)=>(s.hist[t]||[]).find(x=>x.d===d);
 const a=row(s1,'POUL',A.d);
 ok('A history row open masked (o null)',!!a&&a.o===null,a&&a.o);
 ok('A history row marked estimated (eo=1, om=1)',!!a&&a.eo===1&&a.om===1,a&&[a.eo,a.om]);
 ok('A original kept on the row for audit (oa=ox=7.01)',!!a&&a.oa===7.01&&a.ox===7.01,a&&[a.oa,a.ox]);
 ok('A original kept in S.mig.audit',!!(s1.mig&&s1.mig.audit&&s1.mig.audit['POUL|'+A.d]===7.01),s1.mig&&s1.mig.audit);
 const aq=s1.ohlc.POUL;
 ok('A session record open masked too',!!aq&&aq.o===null&&aq.om===1,aq&&[aq.o,aq.om]);
 ok('A session record keeps date/high/low/volume',!!aq&&aq.d===A.d&&aq.h===A.h&&aq.l===A.l&&aq.v===A.v,aq);
 const bq=row(s1,'JUFO',B.d);
 ok('B manual history open untouched',!!bq&&bq.o===20.61&&!bq.om&&!bq.eo,bq);
 ok('B manual session open untouched',!!(s1.ohlc.JUFO&&s1.ohlc.JUFO.o===20.61&&!s1.ohlc.JUFO.om),s1.ohlc.JUFO);
 eq('C real 11-26 row untouched',row(s1,'POUL','2026-11-26'),seeded.rowC);
 const dq=row(s1,'MFPC',D.d);
 ok('D marked manual open survives (man=1 beats the value test)',!!dq&&dq.o===40.55&&dq.man===1&&!dq.om,dq);
 const maskedHist=[].concat(...Object.values(s1.hist)).filter(x=>x.om===1).length;
 const maskedOhlc=Object.values(s1.ohlc).filter(q=>q.om===1).length;
 ok('only case A was masked (1 history row + 1 session record)',maskedHist===1&&maskedOhlc===1,{maskedHist,maskedOhlc});
 eq('lots unchanged',s1.lots,seeded.lots);
 eq('cash unchanged',s1.cash,seeded.cash);
 eq('nextId unchanged',s1.nextId,seeded.nextId);
 eq('settings unchanged',s1.settings,seeded.settings);
 eq('prices unchanged',s1.prices,seeded.prices);
 eq('history row count unchanged',Object.keys(s1.hist).reduce((n,t)=>n+s1.hist[t].length,0),seeded.nHist);
 ok('migration flag set',!!(s1.mig&&s1.mig.openWithdraw2===1),s1.mig);
 const read=async t=>{await nav('#/stock/'+t+'/tech',2400);
   return p.evaluate(()=>{const m=document.body.textContent.replace(/\s+/g,' ').match(/آخر جلسة \d\d\/\d\d\/\d{4}.{0,70}/);return m?m[0]:''})};
 const rA=await read('POUL');ok('A readout hides the withdrawn open (آخر جلسة 03/12/2026: فتح —)',/03\/12\/2026/.test(rA)&&/فتح\s*—/.test(rA),rA);
 const rB=await read('JUFO');ok('B readout shows the manual open (آخر جلسة 02/12/2026: فتح 20.610)',/02\/12\/2026/.test(rB)&&/فتح\s*20\.61/.test(rB),rB);
 const rD=await read('MFPC');ok('D readout shows the marked manual open (فتح 40.550)',/فتح\s*40\.55/.test(rD),rD);
 await nav('#/home',1500);
 const s2=await st();
 eq('second load changes nothing',s2,s1);
 ok('no page errors while loading',PAGEERR.length===0,PAGEERR);
 await p.close();await b.close();sv.close();
 console.log(fails?'\n'+fails+' FAILED':'\nall checks passed');
 process.exit(fails?1:0)})().catch(e=>{console.error(e);process.exit(2)});
