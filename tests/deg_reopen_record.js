/* deg_reopen_record.js — 24 ديسمبر 2026
   قرار 24/12: الربع اللي بيتحسن بيفتح التعزيز تلقائيًا، لكن نتيجة المراجعة تفضل في السجل مش بتتمسح.
   الاختبار: السجل مشتق من الصفوف المخزنة (مفيش حالة جديدة)، والمفتوح بيتقفل تلقائيًا لما الربع يتحسن،
   والسطر بيقول الاتنين. تشغيل: node tests/deg_reopen_record.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9775);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 the history is derived, not stored', /function degEpisodes\(tk\)/.test(html)&&!/S\.degLog|S\.deg=/.test(html));
ok('2 it uses the same rule and the same fair-value adjustment', /const g=degRule\(mO,mN,P0,L0\)/.test(html)&&/const both=\(isN\(r\.fv\)&&isN\(p\.fv\)\)/.test(html));
ok('3 the card renders the line', /degFlagLine\(tk\)\+degEpisodeLine\(tk\)/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const get=t=>({ep:degEpisodes(t),line:degEpisodeLine(t),flag:(function(){try{const d=deterFlag(t);return !!(d&&d.state==='ok'&&d.flag)}catch(e){return null}})()});
  const out={};
  ['BONY','MFPC','POUL'].forEach(t=>{out[t]=get(t)});
  let rg=null;try{rg=reinfConds('BONY')}catch(e){}
  out._bonyDeg=rg?rg.conds.filter(c=>c.k==='deg')[0]:null;
  return out;});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const bony=o.BONY, mfpc=o.MFPC;
 ok('4 the history runs in order and covers the quarters with a year-earlier match', bony.ep.length>0&&bony.ep.every((e,i)=>i===0||bony.ep[i-1].q<e.q), bony.ep.map(e=>e.q));
 ok('5 BONY: the last quarter is clear while an earlier one was flagged', bony.ep[bony.ep.length-1].flag===false&&bony.ep.slice(0,-1).some(e=>e.flag), bony.ep.map(e=>[e.q,e.flag]));
 ok('6 BONY line says it reopened by itself and the result is kept', /اتقفل تلقائيًا/.test(bony.line)&&/النتيجة محفوظة مش ممسوحة/.test(bony.line), bony.line);
 ok('7 the reopen is live: BONY has no deterioration flag and the add condition is met', bony.flag===false&&o._bonyDeg&&o._bonyDeg.state==='met', {flag:bony.flag,deg:o._bonyDeg});
 ok('8 MFPC: the episode is still open and the line says so', mfpc.ep[mfpc.ep.length-1].flag===true&&/مفتوح على ربع/.test(mfpc.line), mfpc.line);
 ok('9 the open line carries the margin comparison', /هامش تشغيل [\d.]+% ← [\d.]+%/.test(mfpc.line), mfpc.line);
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
