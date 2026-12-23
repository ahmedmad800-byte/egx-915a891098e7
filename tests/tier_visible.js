/* tier_visible.js — S3 (14 ديسمبر 2026): التدرج لازم يكون **ظاهر في الصفحة**، مش موجود في دالة ميتة.
   الاختبار بيقرا النص المرسوم في DOM لصفحة السهم (كارت القرار) لثلاث حالات:
     ADIB — سقف مكتوب 35% + اتجاه أرباح موجود
     ARCC — بلا سقف + اتجاه أرباح موجود
     AMIA — بلا سقف + اتجاه الأرباح غير متاح
   تشغيل: node tests/tier_visible.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9749);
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
  const grab=(tk)=>{location.hash='#/stock/'+tk+'/overview';route();
   const el=document.getElementById('decBlock');
   const t=el?(el.textContent||''):'';
   return {tk:tk,len:t.length,hasTier:/تدرج الجودة/.test(t),hasOff:/غير مفعّل/.test(t),
     hasHist:/الأرباح التاريخية \(سنة\/سنة\)/.test(t),hasNoTrend:/اتجاه الأرباح غير متاح/.test(t),
     line:(t.match(/ظل \(تدرج الجودة\)[^\n]{0,120}/)||[''])[0]}};
  return ['ADIB','ARCC','AMIA'].map(grab);
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 o.forEach(r=>{
  ok(r.tk+': التدرج ظاهر في كارت القرار',r.hasTier&&r.hasOff,r);
 });
 const adib=o.find(x=>x.tk==='ADIB'), amia=o.find(x=>x.tk==='AMIA');
 ok('ADIB: وسم «الأرباح التاريخية (سنة/سنة)» ظاهر',adib&&adib.hasHist,adib);
 ok('AMIA: «اتجاه الأرباح غير متاح» ظاهر',amia&&amia.hasNoTrend,amia);
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify(o));
 process.exit(fails?1:0);
})();
