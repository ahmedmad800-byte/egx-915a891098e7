/* ADIB: الحدث الواحد له ثلاث تواريخ وبأساس مختلف (قرار 11 ديسمبر 2026).
   10/11/2025 تطبيع البائع (أساس السلسلة المعدّلة) · 17/11/2025 ex البورصة (أساس الوقف الحقيقي) ·
   11/05/2026 إصدار وقيد الأسهم. والاختبار بيتحقق إن السلسلة مازالت على 10/11، والوقف بقى على 17/11،
   ومفتاح الـdedup ماتغيرش، وحجم ما قبل الحدث مابقاش بيتضرب في المعامل. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require('/tmp/node_modules/puppeteer-core');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(__dirname+'/..',9691);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:9691/index.html');await sleep(11000);
 const out=await p.evaluate(()=>{
  const raw=EGXD.ce.filter(e=>e.t==='ADIB')[0];
  const ev=caEvents('ADIB')[0], st=caEventsForStops('ADIB')[0];
  const bh=baseHist('ADIB'), i=bh.findIndex(x=>x.d==='2025-11-09');
  const rawI=EGXD.dates.indexOf('2025-11-09');
  const ph=baseHist('POUL'), pi=ph.findIndex(x=>x.d==='2026-09-21'), praw=EGXD.dates.indexOf('2026-09-21');
  return {raw:raw,ev:ev,st:st,keyEq:caKey('ADIB',ev)===caKey('ADIB',st),keyVal:caKey('ADIB',ev),
   bhV:bh[i]?bh[i].v:null, rawV:EGXD.px.ADIB.v[rawI], bhC:bh[i]?bh[i].c:null, rawC:EGXD.px.ADIB.c[rawI],
   poulV:ph[pi]?ph[pi].v:null, poulRawV:EGXD.px.POUL.v[praw],
   poulKey:caKey('POUL',caEvents('POUL').filter(e=>e.k>0)[0]), poulStopD:caEventsForStops('POUL').filter(e=>e.k>0)[0].d,
   poulExp:Math.exp(ceLn('POUL').reduce((s,e)=>s+((e.d>'2026-09-21'&&e.voladj)?e.ln:0),0)), adibExp:Math.exp(ceLn('ADIB').reduce((s,e)=>s+((e.d>'2025-11-09'&&e.voladj)?e.ln:0),0))};
 });
 await b.close();sv.close();
 const f=[];
 if(errs.length)f.push('pageerror: '+errs[0]);
 if(out.raw.d!=='2025-11-10')f.push('ce.d moved: '+out.raw.d);
 if(out.raw.d_splice!=='2025-11-10'||out.raw.d_ex!=='2025-11-17'||out.raw.d_list!=='2026-05-11')f.push('named dates wrong');
 if(out.raw.voladj!==false)f.push('voladj not false on ADIB');
 if(out.ev.d!=='2025-11-10')f.push('price event date changed: '+out.ev.d);
 if(out.st.d!=='2025-11-17')f.push('stop basis not ex date: '+out.st.d);
 if(!out.keyEq)f.push('dedup key changed between price and stop events: '+out.keyVal);
 if(Math.abs(out.bhV-out.rawV)>1e-6)f.push('ADIB volume still scaled before splice: '+out.bhV+' vs raw '+out.rawV);
 if(Math.abs(out.bhC-23.08)>0.01)f.push('ADIB price before splice not 23.08: '+out.bhC);
 if(Math.abs(out.poulV/out.poulRawV-out.poulExp)>1e-6)f.push('POUL volume adjustment changed: '+(out.poulV/out.poulRawV).toFixed(4)+' vs expected '+out.poulExp.toFixed(4));
 if(out.poulExp<=1.5)f.push('POUL expected factor lost (should still include the merger): '+out.poulExp.toFixed(4));
 if(Math.abs(out.adibExp-1)>1e-9)f.push('ADIB expected volume factor not 1: '+out.adibExp);
 if(out.poulStopD!=='2026-09-27')f.push('POUL stop date changed: '+out.poulStopD);
 console.log('ADIB price/stop/list:',out.ev.d,'/',out.st.d,'/',out.raw.d_list,'| key',out.keyVal);
 console.log('ADIB vol 09/11 baseHist',out.bhV,'raw',out.rawV,'| price',out.bhC,'(raw',out.rawC+')');
 console.log('POUL vol ratio',(out.poulV/out.poulRawV).toFixed(4),'expected',out.poulExp.toFixed(4),'| stop date',out.poulStopD);
 console.log('FAILS',f.length,JSON.stringify(f));
 if(f.length)process.exit(1);
})();
