/* internal_transfer.js — قرار صاحب المشروع 22/12/2026: نوع حركة كاش جديد «تحويل داخلي» (تحويل للكلاود).
   الحكم الحرفي: مش سحب، ومش بيقلل الإيداع الكلي، ومش تدفق خارجي في العائد؛ الكلاود بيتحسب كاش داخل
   إجمالي المحفظة وفي مقام الأوزان (قرار 13/12)؛ عائد الكلاود (الفرق بين رصيده والتحويلات) جزء من مكسب المحفظة.
   Run from the repo root:  node tests/internal_transfer.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9196);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+String(g).slice(0,300)))}};
const near=(a,b,e)=>Math.abs(a-b)<=(e||0.005);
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
  const seed=(o)=>{S.lots.length=0;(S.cash||[]).length=0;S.sells=[];S.revlog=[];let id=1;
   if(!o.bare){
    S.lots.push({id:id++,tk:'MFPC',date:'2026-11-08',qty:40,rem:40,price:40.00,fee:5.00});
    S.lots.push({id:id++,tk:'ADIB',date:'2026-10-01',qty:80,rem:80,price:50.00,fee:0});
    S.lots.push({id:id++,tk:'JUFO',date:'2026-10-01',qty:120,rem:120,price:25.00,fee:0});
   }
   (o.cash||[]).forEach(c=>S.cash.push(Object.assign({},c)));
   S.settings.cap={sav:o.sav||0,mon:0};RCdirty++;RC=null;RCkey='';};
  const rcW=()=>{const T=totals(),rc=getRC(),base=Math.max(0,T.mv+Math.max(0,T.cash)+T.sav);
   return {T:{mv:T.mv,cash:T.cash,sav:T.sav,total:T.total,port:T.port},
    rows:owned().map(t=>{const q=position(t),x=rc[t]||{},lv=x.lv||{};
     return {t:t,mv:q.mv,BB:lv.BB!=null?lv.BB*100:null,exp:base>0?q.mv/base*100:null}})}};
  const BASE=[{date:'2026-11-01',type:'إيداع',amt:20000},{date:'2026-12-03',type:'سحب',amt:2000}];
  // أ) الحركة الجديدة موجودة
  seed({sav:6045,cash:BASE.concat([{date:'2026-12-05',type:'تحويل داخلي',amt:6000,txt:'تحويل لحساب الادخار السحابي'}])});
  const A={cash:cashBalance(),rows:cashRows(),nd:netDeposits(),gd:grossDeposits(),ti:transfersIn(),
   w:rcW(),neg:wNeg(),dash:wDash(),ps:perfSeries()};
  // ب) نفس الحركة مسجّلة كسحب (السلوك القديم) — عشان نقارن
  seed({sav:6045,cash:BASE.concat([{date:'2026-12-05',type:'سحب',amt:6000,txt:'x'}])});
  const B={cash:cashBalance(),nd:netDeposits(),w:rcW(),ps:perfSeries()};
  // ج) من غير الحركة خالص، كلاود صفر — لاختبار حياد التحويل في سلسلة الأداء
  seed({sav:0,cash:BASE});
  const C0={ps:perfSeries()};
  seed({sav:0,cash:BASE.concat([{date:'2026-12-05',type:'تحويل داخلي',amt:6000}])});
  const C1={ps:perfSeries(),cash:cashBalance()};
  // د) رصيد سالب: تحويل أكبر من الكاش
  seed({bare:true,sav:5000,cash:[{date:'2026-11-01',type:'إيداع',amt:1000},{date:'2026-12-05',type:'تحويل داخلي',amt:5000}]});
  const D={cash:cashBalance(),neg:wNeg(),dash:wDash(),nd:netDeposits(),T:totals()};
  // هـ) الواجهة فيها النوع
  const html=More('update'); // شاشة إدخال الحركة (صفقة + حركة كاش)
  return {A:A,B:B,C0:C0,C1:C1,D:D,ui:html.indexOf('<option>تحويل داخلي</option>')>=0,
   uiNote:html.indexOf('تحويل داخلي')>=0};
 });

 const A=R.A,B=R.B;
 // 1) الكاش بيقل بمقدار التحويل (فلوس خرجت من حساب التداول)
 const cost=40*40+5+80*50+120*25; // 1605+4000+3000
 ok('1 رصيد الكاش = إيداعات − سحوبات − تحويلات − تكلفة الشرا',near(A.cash,20000-2000-6000-cost,0.01),A.cash);
 // 2) معادلة دفتر الكاش بتقفل (آخر رصيد تراكمي = cashBalance)
 const last=A.rows.length?A.rows[A.rows.length-1].run:null;
 ok('2 معادلة دفتر الكاش بتقفل (آخر run = cashBalance)',last!=null&&near(last,A.cash,0.005),{last,cash:A.cash});
 // 3) التحويل مش سحب ومش بيقلل الإيداع الكلي
 ok('3 صافي الإيداعات = إيداعات − سحوبات بس (التحويل مش سحب)',near(A.nd,18000,0.001),A.nd);
 ok('4 إجمالي الإيداعات مابيتأثرش بالتحويل',near(A.gd,20000,0.001),A.gd);
 ok('5 مجموع التحويلات الداخلية = 6,000',near(A.ti,6000,0.001),A.ti);
 ok('6 مقارنة: لو اتسجل «سحب» كان صافي الإيداعات بقى 12,000',near(B.nd,12000,0.001),B.nd);
 // 4) الكلاود داخل إجمالي المحفظة ومقام الأوزان
 ok('7 الإجمالي = أسهم + كاش + كلاود',near(A.w.T.total,A.w.T.mv+A.w.T.cash+A.w.T.sav,0.01),A.w.T);
 ok('8 الكلاود (6,045) داخل الإجمالي',near(A.w.T.total-A.w.T.port,6045,0.001),A.w.T.total-A.w.T.port);
 A.w.rows.forEach(r=>ok('9 وزن '+r.t+' = mv ÷ (أسهم + كاش + كلاود)',r.BB!=null&&near(r.BB,r.exp,0.02),{BB:r.BB,exp:r.exp}));
 // 5) حياد التحويل في العائد الزمني: السلسلة نفسها بالحرف مع/بدون التحويل (والكلاود صفر)
 const s0=R.C0.ps,s1=R.C1.ps;
 ok('10 سلسلة الأداء بتشتغل في الحالتين',s0.ok&&s1.ok,{a:s0.why,b:s1.why});
 if(s0.ok&&s1.ok){
  ok('11 عدد الأيام واحد',s0.days.length===s1.days.length,{a:s0.days.length,b:s1.days.length});
  const dv=s0.V.map((v,i)=>Math.abs(v-s1.V[i]));const mx=Math.max(...dv);
  ok('12 قيمة المحفظة اليومية مابيتغيرش بالتحويل (فرق أقصى < 0.01)',mx<0.01,{mx,i:dv.indexOf(mx)});
  const dt=Math.max(...s0.twr.map((v,i)=>Math.abs(v-s1.twr[i])));
  ok('13 العائد الزمني مابيتأثرش بالتحويل (فرق أقصى < 0.001 نقطة)',dt<0.001,dt);
  const fsum=s1.flows.reduce((a,x)=>a+x,0);
  ok('14 التدفقات الخارجية في السلسلة = 18,000 (التحويل مش تدفق)',near(fsum,18000,0.01),fsum);
 }
 // 6) رصيد سالب: التحويل بيخلي الكاش سالب والتطبيق بيحذّر
 ok('15 تحويل أكبر من الكاش ⇒ رصيد سالب مسجّل',near(R.D.cash,-4000,0.001),R.D.cash);
 ok('16 حاجز الكاش السالب شغّال (wNeg)',R.D.neg===true,R.D.neg);
 ok('17 شريحة الوزن بتقول «رصيد النقد سالب»',String(R.D.dash).indexOf('سالب')>=0,R.D.dash);
 ok('18 الرصيد السالب مابيغيّرش صافي الإيداعات',near(R.D.nd,1000,0.001),R.D.nd);
 // 6ب) معادلة الأداء بتقفل: إجمالي الأداء = غير محقق + محقق + توزيعات + عائد الكلاود
 const eq=await p.evaluate(()=>{S.lots.length=0;(S.cash||[]).length=0;S.sells=[];let id=1;
  S.lots.push({id:id++,tk:'ADIB',date:'2026-10-01',qty:80,rem:80,price:50.00,fee:0});
  S.lots.push({id:id++,tk:'JUFO',date:'2026-10-01',qty:40,rem:40,price:20.00,fee:0});
  S.cash.push({date:'2026-11-01',type:'إيداع',amt:20000});
  S.cash.push({date:'2026-12-05',type:'تحويل داخلي',amt:6000});
  S.settings.cap={sav:6045,mon:0};RCdirty++;RC=null;RCkey='';
  const T=totals(),PF=pfBreak(),nd=netDeposits();
  const totalPl=T.total-nd,sum=T.pl+PF.real+PF.div+(T.sav-transfersIn());
  return {totalPl:totalPl,sum:sum,gap:totalPl-sum};});
 ok('22 معادلة الأداء بتقفل مع التحويل الداخلي (فرق < 0.005)',Math.abs(eq.gap)<0.005,eq);
 // 7) الواجهة
 ok('19 نوع «تحويل داخلي» موجود في اختيار نوع الحركة',R.ui===true,R.ui);
 ok('20 في شرح تحت الخانة بيوضّح إنه مش سحب',R.uiNote===true,R.uiNote);
 ok('23 مفيش أخطاء صفحة',ERR.length===0,JSON.stringify(ERR));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
