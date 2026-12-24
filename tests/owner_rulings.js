/* owner_rulings.js — 24 ديسمبر 2026
   قرارات أحمد التلاتة: (١) كسر الدعم تنبيه بيمسك التعزيز لحد الارتداد، مش شرط فتح.
   (٢) السهم المملوك: المراجعة تفضل مفتوحة لحد ما يسجّل قراره. (٣) تحسن الربع الواحد يتقارن
   بالأرباع اللي قبله، ويتقال موسمي ولا تشغيلي، والموسمي مش بيتحسب تحسن.
   تشغيل: node tests/owner_rulings.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9873);
const PF=JSON.parse(fs.readFileSync('/tmp/live_state.json','utf8'));
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 the support break is worded as an alert, not a condition to open', /كسر دعم — تنبيه مش بوابة/.test(html)&&/خطر زيادة المركز أو الشراء قبل توقف الهبوط وارتداد مؤكد/.test(html));
ok('2 the owned review is held open by a written rule', /بتفضل مفتوحة لحد ما تسجّل قرارك/.test(html));
ok('3 the seasonal test is written and labelled', /function degSeason\(/.test(html)&&/تحسن موسمي مش تشغيلي/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.evaluateOnNewDocument(pf=>{try{localStorage.setItem('egx_real_v1',pf)}catch(e){}},JSON.stringify(PF));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const g=t=>{try{return reinfConds(t).conds.filter(c=>c.k==='brk'||c.k==='rev').map(c=>({k:c.k,state:c.state,note:(c.note||'').replace(/<[^>]*>/g,'')}))}catch(e){return []}};
  const jufo=g('JUFO'), adib=g('ADIB');
  const seas={};['EFID','EFIH','ORWE','ADIB','JUFO'].forEach(t=>{const s=degSeason(t);seas[t]={kind:s.kind,why:s.why}});
  const all=Object.keys(window.QALL||{}).filter(t=>t!=='__meta__').map(t=>{let d=null;try{d=deterFlag(t)}catch(e){}
   return {t,flag:d&&d.flag,seasonal:d&&d.seasonal}});
  return {jufo,adib,seas,all,owned:owned()};});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const jb=o.jufo.find(c=>c.k==='brk'), jr=o.jufo.find(c=>c.k==='rev');
 ok('4 JUFO has a confirmed break: the break line warns and holds', jb&&jb.state==='failed'&&/خطر زيادة المركز/.test(jb.note)&&/ارتداد مؤكد/.test(jb.note), jb);
 ok('5 JUFO is owned with an open review: the review holds the add', o.owned.includes('JUFO')&&jr&&jr.state==='failed'&&/بتفضل مفتوحة لحد ما تسجّل قرارك/.test(jr.note), jr);
 ok('6 ADIB (owned, no open review) is not held by the review line', !/بتفضل مفتوحة/.test((o.adib.find(c=>c.k==='rev')||{}).note||''), o.adib);
 ok('7 a seasonal improvement is labelled, not counted', o.seas.EFID.kind==='seasonal'&&/موسمي/.test(o.seas.EFID.why), o.seas.EFID);
 ok('8 an operating improvement is labelled as such', o.seas.ADIB.kind==='operating', o.seas.ADIB);
 ok('9 the seasonal rule holds no flag open today (no side effect)', o.all.every(x=>!x.seasonal), o.all.filter(x=>x.seasonal));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
