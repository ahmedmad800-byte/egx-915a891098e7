/* mg_no_fv_suspend.js — 24 ديسمبر 2026
   قرار أحمد 12:13: «دراسة الدمج مجرد دراسة لم يتك اتخاذ اي إجراء لي توقف قيمتها».
   الاختبار بيتأكد إن دراسة الدمج (mg) مش سبب لوقف القيمة العادلة: الوقف بقى من فلاج التدهور وحده،
   وإن قفل الشراء لحد 01/01/2027 لسه مكانه. تشغيل: node tests/mg_no_fv_suspend.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9756);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
/* ---- source ---- */
const fvBody=(html.split('function fvSuspended(tk){')[1]||'').split('\nfunction ')[0];
ok('1 fvSuspended does not read the merger study', fvBody.length>0&&!/\bmg\b/.test(fvBody.replace(/دراسة الدمج|قرار أحمد|\/\*[\s\S]*?\*\//g,'')), fvBody.slice(0,120));
ok('2 the decision-side mirror does not suspend the value at all', /const fvSus=false;/.test(html)&&!/const fvSus=!!\(/.test(html));
ok('3 the suspended-value card no longer names the merger study', html.indexOf('أو دراسة الدمج')===-1);
ok('4 the merger line says it is a buying lock, not a value suspension', html.indexOf('ومش وقف للقيمة العادلة')>-1);
ok('5 the buying lock itself is untouched', /if\(x\.mg\)dk\.push/.test(html)&&/dec=\(Jr>=P\.recBuy&&GA=='شراء الآن'&&!mg&&!evNeg/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const R=getRC(),rows=[];
  Object.keys(R).forEach(t=>{const x=R[t];if(!x||!x.lv)return;let d=null;try{d=deterFlag(t)}catch(e){}
   rows.push({t:t,mg:!!x.mg,deter:!!(d&&d.state==='ok'&&d.flag),susp:(function(){try{return fvSuspended(t)}catch(e){return 'err'}})()});});
  location.hash='#/stock/MFPC/overview';route();
  const el=document.getElementById('decBlock');
  return {rows:rows,mfpcText:el?(el.textContent||''):''};});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('6 read all stocks', o.rows.length>=30, o.rows.length);
 ok('7 no stock is suspended at all, whatever its deterioration flag', o.rows.every(r=>r.susp===false),
   o.rows.filter(r=>r.susp!==false).map(r=>[r.t,r.mg,r.deter,r.susp]));
 const mgs=o.rows.filter(r=>r.mg);
 ok('8 the merger study still exists on the stock that has one', mgs.length>0&&mgs.every(r=>r.t==='MFPC'), mgs.map(r=>r.t));
 ok('9 no stock is suspended by the merger study alone', o.rows.every(r=>!(r.mg&&!r.deter&&r.susp)), o.rows.filter(r=>r.mg&&!r.deter&&r.susp).map(r=>r.t));
 ok('10 no line anywhere claims the value is suspended by the study', html.indexOf('القيمة العادلة معلقة')===-1);
 ok('11 the merger line states the buying lock and denies the value suspension',
   /الشراء الجديد مقفول/.test(html)&&/ومش وقف للقيمة العادلة/.test(html));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
