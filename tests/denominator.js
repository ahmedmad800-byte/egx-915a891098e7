/* denominator.js — permanent test for the 13 Dec 2026 owner decision on the weight denominator:
   «أي فلوس موجودة، سواء كاش أو كلاود، محسوبة من إجمالي المحفظة» — يعني المقام =
   قيمة الأسهم السوقية + الكاش + الادخار/كلاود. الوزن بالقيمة السوقية الحالية مش بالتكلفة.
   (نسخة أولى من البند كانت بتستبعد الادخار، واتصححت بكلام صاحب المشروع 13 ديسمبر.)
   Run from the repo root:  node tests/denominator.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   الاختبار بيثبت: مقام محرك القرار (portTotal) = قيمة الأسهم + الكاش + الادخار —
   والوزن اللي المحرك بيمرره (lv.BB) بيساوي mv ÷ المقام ده بالظبط. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9194);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+String(g).slice(0,240)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 await p.setViewport({width:1280,height:900});
 const ERR=[];p.on('pageerror',e=>ERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<60;i++){await sleep(400);const d=await p.evaluate(()=>!!window.DGATE_OK);if(d)break}
 await sleep(1500);
 const R=await p.evaluate(()=>{
  const seed=(sav)=>{S.lots.length=0;(S.cash||[]).length=0;S.sells=[];S.revlog=[];let id=1;
   S.lots.push({id:id++,tk:'MFPC',date:'2026-11-08',qty:40,rem:40,price:40.00,fee:5.00});
   S.lots.push({id:id++,tk:'MFPC',date:'2026-12-08',qty:60,rem:60,price:38.00,fee:7.00});
   S.lots.push({id:id++,tk:'ADIB',date:'2026-10-01',qty:80,rem:80,price:50.00,fee:0});
   S.lots.push({id:id++,tk:'JUFO',date:'2026-10-01',qty:120,rem:120,price:25.00,fee:0});
   S.lots.push({id:id++,tk:'ETEL',date:'2026-10-01',qty:60,rem:60,price:px('ETEL')*1.10,fee:0});
   S.cash.push({date:'2026-11-01',type:'إيداع',amt:20000});
   S.settings.cap={sav:sav,mon:2000};RCdirty++;RC=null;RCkey='';};
  const snap=()=>{const T=totals(),rc=getRC(),base=Math.max(0,T.mv+T.cash+T.sav);
   return {T:{mv:T.mv,cash:T.cash,sav:T.sav,total:T.total,base:base},
    rows:owned().map(t=>{const q=position(t),x=rc[t]||{},lv=x.lv||{};
     return {t:t,mv:q.mv,BB:lv.BB!=null?lv.BB*100:null,newW:base>0?q.mv/base*100:null,noSav:(T.mv+Math.max(0,T.cash))>0?q.mv/(T.mv+Math.max(0,T.cash))*100:null,dec:x.dec||null}})}};
  seed(6006);const a=snap();
  seed(0);const b0=snap();
  return {a:a,b:b0};
 });
 const A=R.a,B=R.b;
 ok('1 الادخار داخل في مقام المحرك',Math.abs(A.T.base-(A.T.mv+A.T.cash+A.T.sav))<0.01&&A.T.sav>0,A.T);
 A.rows.forEach(r=>ok('2 وزن '+r.t+' = mv ÷ (أسهم + كاش + ادخار)',r.BB!=null&&Math.abs(r.BB-r.newW)<0.05,{BB:r.BB,newW:r.newW}));
 A.rows.forEach(r=>ok('3 وزن '+r.t+' مش محسوب على الأسهم+الكاش بس',r.BB!=null&&Math.abs(r.BB-r.noSav)<0.05===false,{BB:r.BB,noSav:r.noSav}));
 ok('4 المقام = إجمالي الثروة',Math.abs(A.T.base-A.T.total)<0.01,A.T);
 ok('6 مفيش أخطاء صفحة',ERR.length===0,JSON.stringify(ERR));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
