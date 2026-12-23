/* stop_vs_close.js — 14 ديسمبر 2026: الوقف لازم يبقى تحت آخر إغلاق، لكل سهم، على أي بيانات.
   الحالة اللي فتحت الباب: OLFI — دعم «لمستين · 6 شهور» طلع 19.45 وآخر إغلاق 19.42 (الوقف فوق السعر).
   البوابة بقت صريحة في stopFor: أي أساس فوق الإغلاق يترفض، والوقف يرجع لأدنى إغلاق 126 جلسة،
   ولو ده كمان فوق الإغلاق مفيش وقف. مستقلة عن تحديث الأسعار.
   تشغيل: node tests/stop_vs_close.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9747);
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
  /* القياس على آخر إغلاق مؤكد (نفس اللي stopStatus بيقيس عليه)، مش على السعر اللحظي. */
  const rows=RAW.map(r=>{const t=r[0];let sf=null;try{sf=stopFor(t)}catch(e){}
   const lb=(S.hist[t]||[]).slice(-1)[0],close=(lb&&isN(lb.c)&&lb.c>0)?lb.c:null;
   return {tk:t,px:px(t),close:close,stop:sf?sf.v:null,txt:sf?sf.txt:null}}).filter(x=>x.stop!=null);
  return {rows:rows,total:RAW.length};
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const bad=o.rows.filter(r=>{const c=(r.close!=null?r.close:r.px);return !(r.stop<c)});
 ok('كل وقف محسوب تحت آخر إغلاق مؤكد',bad.length===0,bad.map(r=>({tk:r.tk,close:r.close,px:r.px,stop:r.stop})));
 ok('فيه أوقاف محسوبة أصلاً (الاختبار مش فاضي)',o.rows.length>=5,o.rows.length);
 ['POUL','OLFI','CLHO'].forEach(t=>{
  const r=o.rows.find(x=>x.tk===t);
  ok(t+' وقفه تحت الإغلاق',!r||r.stop<(r.close!=null?r.close:r.px),r?{close:r.close,px:r.px,stop:r.stop}:null);
 });
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify(bad.slice(0,6)));
 process.exit(fails?1:0);
})();
