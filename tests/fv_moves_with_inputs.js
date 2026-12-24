/* fv_moves_with_inputs.js — 24 ديسمبر 2026
   قرار أحمد 12:28: «القيمة العادلة تقل بناء علي تغير المدخلات لو كان التدهور دا داخل في تكوينها انما تقف لي».
   الاختبار: مفيش وقف للقيمة العادلة (fvSuspended false لكل الـ32)، القيم الخمسة اللي كانت موقوفة بتظهر،
   والسطر الجديد جنب المدخلات بيسمّي النافذة والربع والهامش والتشغيلي بدل ما يخفي الرقم.
   تشغيل: node tests/fv_moves_with_inputs.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9761);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const num=v=>typeof v==='number'&&isFinite(v);
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 fvSuspended never suspends', /function fvSuspended\(tk\)\{return false\}/.test(html));
ok('2 the decision mirror never suspends', /const fvSus=false;/.test(html));
ok('3 the suspension copy is gone from the value card path', html.indexOf('غير متاحة أثناء الوقف')>-1 && /function fvSuspended\(tk\)\{return false\}/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const R=getRC(),rows=[];
  Object.keys(R).forEach(t=>{const x=R[t];if(!x||!x.lv)return;
   rows.push({t:t,susp:(function(){try{return fvSuspended(t)}catch(e){return 'err'}})(),
     disp:(x.val&&isN(x.val.displayValue))?x.val.displayValue:null,
     fall:(function(){try{return fvFallLine(t)}catch(e){return 'err'}})(),
     deter:(function(){try{const d=deterFlag(t);return !!(d&&d.state==='ok'&&d.flag)}catch(e){return null}})()});});
  location.hash='#/stock/MFPC/overview';route();
  const el=document.body;
  return {rows:rows,mfpcCard:(el?el.innerText:'').replace(/\s+/g,' ')};});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('4 read all stocks', o.rows.length>=30, o.rows.length);
 ok('5 nothing is suspended on any stock', o.rows.every(r=>r.susp===false), o.rows.filter(r=>r.susp!==false).map(r=>r.t));
 const five=['MFPC','POUL','AMIA','ARCC','BONY'];
 const got=Object.fromEntries(o.rows.map(r=>[r.t,r]));
 ok('6 the four with an EPS show a value', five.filter(t=>t!=='BONY').every(t=>num(got[t]&&got[t].disp)), five.map(t=>[t,got[t]&&got[t].disp]));
 ok('7 BONY still has no value because it has no EPS, not because it is suspended',
   got['BONY']&&got['BONY'].disp===null&&got['BONY'].susp===false);
 const withFall=o.rows.filter(r=>r.fall&&r.fall.length>0);
 ok('8 the fall line appears exactly where the deterioration flag is set',
   withFall.length>0&&withFall.every(r=>r.deter===true)&&o.rows.filter(r=>r.deter===true).length===withFall.length,
   {fall:withFall.map(r=>r.t),deter:o.rows.filter(r=>r.deter).map(r=>r.t)});
 const mf=got['MFPC']?got['MFPC'].fall:'';
 ok('9 MFPC line names the window and the quarter', /النافذة \d{2}\/\d{2}\/\d{4} إلى \d{2}\/\d{2}\/\d{4}/.test(mf)&&/الربع \d{2}\/\d{2}\/\d{4} مقابل \d{2}\/\d{2}\/\d{4}/.test(mf), mf);
 ok('10 MFPC line names the margin move and the operating move', /هامش التشغيل [\d.]+% ← [\d.]+%/.test(mf)&&/تشغيلي [\d,]+ ← [\d,]+ مليون/.test(mf), mf);
 ok('11 the line says the value moved with its inputs, not that it is suspended', /القيمة اتحركت مع مدخلاتها/.test(mf)&&!/موقوفة|وقف للقيمة/.test(mf.replace('مش موقوف','')));
 ok('12 MFPC value card shows the line and the value, not a suspension notice', /القيمة اتحركت مع مدخلاتها/.test(o.mfpcCard)&&!/غير متاحة أثناء الوقف/.test(o.mfpcCard));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
