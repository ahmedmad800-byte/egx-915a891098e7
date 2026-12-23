/* shares_period.js — S7 (14 ديسمبر 2026): عدد الأسهم الساري في تاريخ نهاية فترة الأرباح.
   العيب اللي كان: EFIH كان بيرجع na لأن العدد بتاريخ 09/12/2026 والنافذة بتنتهي 30/09/2026،
   مع إن العدد ده هو نفسه اللي كان ساري في 30/09 (مفيش تغيير قبل قيد 14/12).
   القاعدة: آخر عدد مطبوع تاريخه ≤ نهاية الفترة، وإلا أقدم عدد مطبوع، وإلا na.
   تشغيل: node tests/shares_period.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9744);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const e=epsCore('EFIH'), t=epsTTM('EFIH');
  const sh=(window.SHARES||{}).tickers||{};
  const pr=(sh['EFIH']||{}).printed||[];
  return {eps:e,ttm:t,printed:pr.map(x=>({asof:x.asof,issued_m:x.issued_m})),fv:(typeof fvFresh==='function')?fvFresh('EFIH'):null};
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('سجل الأعداد المطبوعة موجود لـEFIH',Array.isArray(o.printed)&&o.printed.length>=2,o.printed);
 ok('EFIH بيرجع EPS برقم مش na',o.eps&&!o.eps.na&&typeof o.eps.v==='number',o.eps);
 ok('العدد المستخدم هو 3,466.666667 (الساري قبل قيد 14/12)',o.eps&&Math.abs((o.eps.shares||0)-3466.666667)<0.001,o.eps&&o.eps.shares);
 ok('الأساس مكتوب: عدد مطبوع بتاريخه',!!o.eps&&/^printed@/.test(String(o.eps.sharesBasis)),o.eps&&o.eps.sharesBasis);
 ok('النافذة صح 2025-12-31 → 2026-09-30',o.eps&&o.eps.from==='2025-12-31'&&o.eps.to==='2026-09-30',o.eps&&[o.eps.from,o.eps.to]);
 ok('EPS TTM مش موقوف',o.ttm&&!o.ttm.na,o.ttm&&o.ttm.why);
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify({eps:o.eps&&{v:o.eps.v,sh:o.eps.shares,b:o.eps.sharesBasis,na:o.eps.na},printed:o.printed}));
 process.exit(fails?1:0);
})();
