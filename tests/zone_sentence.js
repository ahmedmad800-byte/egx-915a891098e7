/* zone_sentence.js — 24 ديسمبر 2026
   الباج: كارت القرار كان بيقول «السعر داخل منطقة الدخول الآن» والجملة مولّدة من GA (بوابات 4/5/6)
   مش من اختبار المنطقة، فبتطلع والسعر فوق النطاق وبوابة السعر (3) صفر.
   الاختبار: بيقرا النص المرسوم في كارت القرار لكل الـ32 سهم بحالة محفظة ممولة (كاش بس، مفيش مراكز)
   وبيتأكد إن جملة «داخل منطقة الدخول» ماتطلعش أبدًا وبوابة 3 صفر، وإن اللي بيطلع مكانها بيقول
   فوق/تحت بكام وبالنطاق. تشغيل: node tests/zone_sentence.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9753);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
const SEED=JSON.stringify({cash:[{date:'2026-12-01',type:'إيداع',amt:500000}],lots:[],prices:{},hist:{},settings:{},nextId:1});
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.evaluateOnNewDocument(s=>{try{localStorage.setItem('egx_real_v1',s)}catch(e){}},SEED);
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const rows=await p.evaluate(()=>{
  const out=[];
  const grab=(tk)=>{location.hash='#/stock/'+tk+'/overview';route();
   const el=document.getElementById('decBlock');
   const t=el?(el.textContent||''):'';
   const x=getRC()[tk]||{},lv=x.lv||{},band=x.band||{};
   const z=(function(){try{return zoneInfo(tk)}catch(e){return null}})();
   return {tk:tk,text:t,g3:(x.g?x.g[3]:null),GA:x.GA||'',shown:(function(){try{return decSix(tk).t}catch(e){return null}})(),
     D:lv.D,lo:band.lo,hi:band.hi,side:z?z.side:null,pct:z?z.pct:null};};
  const TK=(typeof RAW!=='undefined'&&RAW&&RAW.length)?RAW.map(r=>r[0]):Object.keys(ST);
  TK.forEach(t=>out.push(grab(t)));
  return out;});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('1 read all 32 stocks', rows.length===32, rows.length);
 ok('2 zoneInfo matches gate 3 on every stock', rows.every(r=>r.g3===1?r.side==='in':(r.g3===0?r.side!=='in':true)),
   rows.filter(r=>r.g3===0&&r.side==='in').map(r=>r.tk));
 const claimIn=rows.filter(r=>/داخل منطقة الدخول/.test(r.text));
 ok('3 «داخل منطقة الدخول» never appears while gate 3 is zero', claimIn.every(r=>r.g3===1), claimIn.map(r=>[r.tk,r.g3]));
 ok('4 «السعر في منطقة الدخول» never appears while gate 3 is zero',
   rows.filter(r=>/السعر في منطقة الدخول/.test(r.text)).every(r=>r.g3===1),
   rows.filter(r=>/السعر في منطقة الدخول/.test(r.text)&&r.g3===0).map(r=>r.tk));
 const outZone=rows.filter(r=>r.g3===0&&/منطقة الدخول/.test(r.text));
 ok('5 outside-zone stocks say فوق/تحت with a percentage', outZone.every(r=>/السعر (فوق|تحت) منطقة الدخول بـ \d+\.\d{2}%/.test(r.text)),
   outZone.map(r=>[r.tk,r.text.match(/السعر (فوق|تحت) منطقة الدخول[^—]{0,30}/)]));
 ok('6 the outside-zone line names the band bounds', outZone.every(r=>{
    const m=r.text.match(/المنطقة ([\d.]+)–([\d.]+)/);return !!m&&Math.abs(+m[1]-r.lo)<0.02&&Math.abs(+m[2]-r.hi)<0.02}), outZone.map(r=>r.tk));
 ok('7 at least one stock exercises the new line', outZone.length>0, outZone.length);
 const cpci=rows.find(r=>r.tk==='CPCI');
 ok('8 CPCI: gate 3 zero, word شراء, sentence says above with the right pct',
   !!cpci&&cpci.g3===0&&cpci.shown==='شراء'&&cpci.side==='above'
   &&cpci.text.indexOf('السعر فوق منطقة الدخول بـ '+ (Math.round((cpci.D/cpci.hi-1)*10000)/100).toFixed(2)+'%')>-1,
   cpci?{tk:cpci.tk,g3:cpci.g3,shown:cpci.shown,side:cpci.side,line:(cpci.text.match(/السعر (فوق|تحت) منطقة الدخول[^—]{0,40}/)||[''])[0]}:null);
 ok('9 no «ينتظر السعر منطقة الدخول» while the price is inside the band',
   rows.filter(r=>/ينتظر السعر منطقة الدخول/.test(r.text)).every(r=>r.side!=='in'),
   rows.filter(r=>/ينتظر السعر منطقة الدخول/.test(r.text)&&r.side==='in').map(r=>r.tk));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
