/* idx_dates.js — 24 ديسمبر 2026
   سلسلة المؤشر لازم يكون مع كل قيمة تاريخ: أي قراءة بالموقع على سلسلة أطول من التواريخ بتقع على جلسة غلط.
   تشغيل: node tests/idx_dates.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9875);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 the index rebuild carries the dates with the values', /EGXD\.dates=base\.concat\(add\)/.test(html));
ok('2 the 20-session EGX30 measure is gone from the code', !/_excess/.test(html)&&!/h\[h\.length-21\]\.c\/h\[h\.length-21\]/.test(html));
ok('3 the reason-for-the-fall condition reads the card measure', /const sg=sigClass\(tk\),ru=priorRun\(tk\)/.test(html)&&/sg\.cls!=='خاص بالسهم'/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{const L={};
  ['EGX30','EGX70','EGX100'].forEach(k=>{L[k]={dates:EGXD.dates.length,vals:EGXD.idx[k].length,
   gaps:EGXD.dates.filter((d,i)=>i<EGXD.idx[k].length&&!d).length,lastD:EGXD.dates[EGXD.dates.length-1]}});
  return {L,hasExcess:(typeof _excess!=='undefined')};});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ['EGX30','EGX70','EGX100'].forEach(k=>ok('4 '+k+': a date for every value', o.L[k].dates===o.L[k].vals&&o.L[k].gaps===0, o.L[k]));
 ok('5 the last index date is the last session', o.L.EGX30.lastD==='2026-12-23', o.L.EGX30.lastD);
 ok('6 the old measure no longer exists at runtime', o.hasExcess===false, o.hasExcess);
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
