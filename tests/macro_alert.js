/* macro_alert.js — permanent test for the 13 Dec 2026 macro-card defect (display, not a decision).
   Run from the repo root:  node tests/macro_alert.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   العيب: تنبيه الماكرو كان بيعرض abs(chg_pct) فبيطلع «6.00% اليوم» — من غير إشارة سالبة، ومن غير
   تاريخ جلسة المصدر، ومن غير منع تكرار. فتسوية الجمعة 11 ديسمبر كانت بتفضل باينة كأنها حركة جديدة
   كل مرة الـpoll يحرّك asof بس.
   قرار أحمد 12 ديسمبر 2026: «تسجيل القراءة الحالية −6%، ومنع تكرار التنبيه عن الحركة نفسها».
   الاختبار ده بيثبت: الإشارة والقيمة كاملة · تاريخ التسوية جنب الرقم · مفيش «اليوم» ·
   مفتاح التنبيه (المتغير + العقد + جلسة المصدر) · تجديد الملف بنفس الجلسة مايعملش تنبيه جديد. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9193);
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
  window.EXPO={vars:{brent:{label:'برنت',type:'سلعة'}},tickers:{AMOC:[{v:'brent',dir:'مستهلك',ev:'سعري',strength:0.57,note:'x'}]}};
  const mk=(asof,session,date,chg,vol)=>({asof:asof,session:session,roll:null,m:{brent:{name:'برنت',
    instrument:'ICE Brent future',contract:"ICE Brent Crude (Feb'27)",ice_sym:'LCOG7',
    date:date,value:84.77,prev_close:90.18,chg_pct:chg,vol20_pct:vol,alert:true}}});
  const out={};
  window.MACRO=mk('2026-12-13T11:35:26+02:00','2026-12-11','2026-12-11',-5.999,2.106);
  out.h1=expLine('AMOC');
  out.seen1=JSON.parse(JSON.stringify((typeof S!=='undefined'&&S.macroSeen)||{}));
  out.h2=expLine('AMOC');
  window.MACRO=mk('2026-12-13T18:02:00+02:00','2026-12-11','2026-12-11',-5.999,2.106);
  out.h3=expLine('AMOC');
  window.MACRO=mk('2026-12-14T10:00:00+02:00','2026-12-13','2026-12-13',-1.234,2.106);
  out.h4=expLine('AMOC');
  window.MACRO=mk('2026-12-14T10:05:00+02:00','2026-12-13','2026-12-13',3.457,2.106);
  out.h5=expLine('AMOC');
  return out;
 });
 const T=s=>String(s||'').replace(/<[^>]*>/g,'').replace(/\s+/g,' ');
 const t1=T(R.h1),t2=T(R.h2),t3=T(R.h3),t4=T(R.h4),t5=T(R.h5);
 ok('1 الإشارة والقيمة كاملة (−6.00%)',/-6\.00%/.test(t1),t1);
 ok('2 مفيش 6.00% من غير إشارة',!/(^|[^-0-9.,])6\.00%/.test(t1),t1);
 ok('3 تاريخ جلسة المصدر «تسوية 11 ديسمبر»',/تسوية 11 ديسمبر/.test(t1),t1);
 ok('4 مفيش «اليوم» في أي حالة',!/اليوم/.test(t1+t2+t3+t4+t5),t1+t2+t3+t4+t5);
 ok('5 تقلب 20 جلسة لسه معروض',/2\.11%/.test(t1),t1);
 ok('6 أول عرض مش متعلّم كمسجل',!/مسجل من/.test(t1),t1);
 ok('7 مفتاح التنبيه = المتغير + العقد + جلسة المصدر',Object.keys(R.seen1||{}).includes("brent|ICE Brent Crude (Feb'27)|2026-12-11"),JSON.stringify(R.seen1));
 ok('8 نفس الجلسة تاني: بيتعلّم مسجل',/مسجل من/.test(t2),t2);
 ok('9 تجديد الملف (asof بس) مبيعملش تنبيه جديد',/مسجل من/.test(t3)&&t3===t2,t3);
 ok('10 جلسة جديدة: تنبيه جديد فعلاً',!/مسجل من/.test(t4)&&/تسوية 13 ديسمبر/.test(t4),t4);
 ok('11 حركة سالبة في جلسة جديدة بإشارة',/-1\.23%/.test(t4),t4);
 ok('12 حركة موجبة بتظهر بـ +',/\+3\.46%/.test(t5),t5);
 ok('13 مفيش أخطاء صفحة',ERR.length===0,JSON.stringify(ERR));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
