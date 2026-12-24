/* mg_lock_expiry.js — 24 ديسمبر 2026
   قرار أحمد: «قرار دراسة طلع من مدة بيوقف شراء لحد امتا لازم مدة وتأثير الخبر ينتهي».
   القفل عنده مدة (MG_LOCK_DAYS=30 من آخر إفصاح رسمي — قرار صاحب المشروع 13/12 بند 4)،
   والاختبار بيتأكد إن السطر بيقول تاريخ السقوط، وإن اللي بيسقط بيقول «انتهت بدون تأكيد» بدل ما يختفي.
   تشغيل: node tests/mg_lock_expiry.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9765);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 the lock has a duration of 30 days from the last official disclosure', /const MG_LOCK_DAYS=30;/.test(html)&&/قفل الدمج 30 يوم كحد أقصى/.test(html));
ok('2 the lock expires when the duration passes', /expired:days!=null&&days>=MG_LOCK_DAYS/.test(html));
ok('3 the lift date is anchor + the duration', /next:anchor\?iso\(new Date\(anchor\.getTime\(\)\+MG_LOCK_DAYS\*864e5\)\):null/.test(html));
ok('4 no card text claims the lock continues with no end', html.indexOf('القفل مستمر')===-1);
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const open={next:'2027-01-01',anchor:'2026-12-02',days:22,review:false,expired:false};
  const done={next:'2027-01-01',anchor:'2026-12-02',days:31,review:true,expired:true};
  const rows=[];const R=getRC();
  Object.keys(R).forEach(t=>{const x=R[t];if(!x||!x.lv)return;if(x.mgInfo)rows.push({t:t,mg:!!x.mg,info:x.mgInfo});});
  let card='';try{location.hash='#/stock/MFPC/overview';route();const el=document.getElementById('decBlock');card=el?el.textContent:''}catch(e){}
  return {openLine:mgLine(open,true),doneLine:mgLine(done,false),nullLine:mgLine(null,false),rows:rows,card:card};});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('5 while the lock is on the line carries the lift date', /لحد 01\/01\/2027/.test(o.openLine)&&/مش وقف للقيمة العادلة/.test(o.openLine), o.openLine);
 ok('6 when it lifts the line says the study ended without confirmation', /انتهت دراسة الدمج بدون تأكيد/.test(o.doneLine)&&/الشراء مفتوح من جديد/.test(o.doneLine), o.doneLine);
 ok('7 no study means no line', o.nullLine==='', o.nullLine);
 ok('8 exactly the stocks with a study carry the info', o.rows.length>0&&o.rows.every(r=>r.t==='MFPC'), o.rows.map(r=>r.t));
 const mf=o.rows.find(r=>r.t==='MFPC');
 ok('9 MFPC lock: lifts 01/01/2027, not expired today', !!mf&&mf.mg===true&&mf.info.next==='2027-01-01'&&mf.info.expired===false, mf?mf.info:null);
 ok('10 MFPC card prints the lift date and not «القفل مستمر»', /لحد 01\/01\/2027/.test(o.card)&&!/القفل مستمر/.test(o.card), o.card.replace(/\s+/g,' ').slice(0,300));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
