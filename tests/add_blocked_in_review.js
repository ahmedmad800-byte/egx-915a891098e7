/* add_blocked_in_review.js — 24 ديسمبر 2026
   السؤال: هل ينفع تعزيز يتنفذ والسهم كلمته «مراجعة» وفلاج التدهور شغال؟
   الاختبار بيسوق مسار التعزيز نفسه (مش بيستنتج): لكل سهم مملوك كلمته «مراجعة» بيتأكد إن
   reinfConds مقفولة، وإن execAction — المنفذ الوحيد — بيرجع «موقوف»، وإن مفيش حجم أمر بيتولد.
   تشغيل: node tests/add_blocked_in_review.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPERCORE||process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9764);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
/* مصدر: أمر الشراء بيتخلق في مكانين — فورم الأمر المعلق اليدوي، ومفيش أي مسار تاني */
ok('1 the only code that pushes an order is the manual pending-order form',
   (html.match(/S\.orders\.push/g)||[]).length===1 && /S\.orders=S\.orders\|\|\[\];S\.orders\.push\(\{tk:\$\('#otk'\)\.value/.test(html));
ok('2 the executor refuses an add before it reaches the zone',
   /if\(an==='تعزيز'\)\{const rg0=reinfConds\(tk\);if\(!rg0\.ok\)/.test(html));
/* محفظة اختبار صناعية: مركزين مملوكين في «مراجعة» — مش بيانات أحمد */
const SEED=JSON.stringify({cash:[{date:'2026-11-01',type:'إيداع',amt:200000}],
 lots:[{id:1,tk:'MFPC',date:'2026-11-01',qty:85,price:38.59,rem:85,fee:6},{id:2,tk:'POUL',date:'2026-11-01',qty:1000,price:7.5,rem:1000,fee:6}],
 prices:{},hist:{},settings:{},nextId:3});
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.evaluateOnNewDocument(s=>{try{localStorage.setItem('egx_real_v1',s)}catch(e){}},SEED);
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const R=getRC(),rows=[];
  Object.keys(R).forEach(t=>{const x=R[t];if(!x||!x.lv)return;
   let shown=null;try{shown=decSix(t).t}catch(e){}
   let rg=null,ea=null,az=null;
   try{rg=reinfConds(t)}catch(e){}
   try{ea=execAction(t)}catch(e){}
   try{az=addZoneRC(t)}catch(e){}
   rows.push({t:t,owned:!!position(t),dec:x.dec,shown:shown,reinfOk:rg?rg.ok:null,
     reinfFailed:rg?rg.failed:null,act:ea?ea.act:null,cls:ea?ea.cls:null,
     sizeQ:(x.size&&isN(x.size.q))?x.size.q:null,sizeFinal:(x.size&&isN(x.size.final))?x.size.final:null,
     azOk:az?!!az.ok:null});});
  return rows;});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('3 read the rows', o.length>=30, o.length);
 const revOwned=o.filter(r=>r.owned&&r.shown==='مراجعة');
 ok('4 there is at least one owned stock in «مراجعة»', revOwned.length>0, revOwned.map(r=>r.t));
 ok('5 every owned stock in «مراجعة» has the add gate closed', revOwned.every(r=>r.reinfOk===false), revOwned.filter(r=>r.reinfOk!==false).map(r=>r.t));
 ok('6 no owned stock in «مراجعة» gets an executor action that authorises an add',
   revOwned.every(r=>!/^تعزيز/.test(String(r.act||''))&&/^(موقوف|مراجعة|تنبيه|بيع|تقليل|لا قرار)/.test(String(r.act||''))),
   revOwned.map(r=>[r.t,r.act]));
 ok('7 no order size is produced for any owned stock in «مراجعة»',
   revOwned.every(r=>r.sizeQ===null&&r.sizeFinal===null), revOwned.map(r=>[r.t,r.sizeQ,r.sizeFinal]));
 const mf=o.find(r=>r.t==='MFPC');
 ok('8 MFPC: displayed مراجعة, add gate closed, executor refuses the add',
   !!mf&&mf.shown==='مراجعة'&&mf.reinfOk===false&&/^موقوف/.test(String(mf.act)),
   mf?{dec:mf.dec,shown:mf.shown,reinfOk:mf.reinfOk,act:mf.act}:null);
 ok('9 MFPC: the add zone itself reads open — the block is the review condition, not the zone',
   !!mf&&mf.azOk===true, mf?mf.azOk:null);
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
