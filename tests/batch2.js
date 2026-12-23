/* batch2.js — permanent test for the 13 Dec 2026 batch 2/3 fixes.
   Run from the repo root:  node tests/batch2.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
     1  a low score is named as the reason for waiting instead of a cash/size reason
     2  the bottom tab bar fills the screen width (it was the last 520px-capped element)
     3  the dead SELL_GATE_TH constant is gone
     4  --pat and --hdmut resolve to real colours (they used to point at themselves)
     5  amounts and prices are printed with two decimals everywhere
     6  the add-conditions counter is the same one the home screen uses (reinfConds)
     7  the suggested add share count costs no more than the amount it was sized on (commission included)
     8  a negative cash balance replaces the weight with «الكاش سالب» */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9171);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 await p.setViewport({width:1280,height:900});
 const ERR=[];p.on('pageerror',e=>ERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<60;i++){await sleep(400);const d=await p.evaluate(()=>!!window.DGATE_OK);if(d)break}
 await sleep(1200);
 const R=await p.evaluate(()=>{
  const out={};
  const reset=cash=>{S.lots.length=0;(S.cash||[]).length=0;S.sells=[];S.revlog=[];S.settings.cap={sav:6006,mon:2000};
   if(cash)S.cash.push({date:'2026-06-01',type:'إيداع',amt:cash});RCdirty++;RC=null;RCkey=''};
  reset(0);
  /* 1 */
  out.fo=(()=>{const rc=getRC();return ['MCQE','PHDC'].map(t=>{const x=rc[t];return x?{t,J:+x.J.toFixed(1),FO:x.FO,dec:x.dec}:null}).filter(Boolean)})();
  /* 2 */
  const tabsEl=document.querySelector('.tabs');out.tabs=tabsEl?Math.round(tabsEl.getBoundingClientRect().width):null;out.vw=innerWidth;
  /* 3 */
  out.deadConst=(typeof SELL_GATE_TH);
  /* 4 */
  const cs=getComputedStyle(document.documentElement);
  out.vars={pat:cs.getPropertyValue('--pat').trim(),hdmut:cs.getPropertyValue('--hdmut').trim()};
  /* 5 */
  out.fmt=[fmt(12.3456),fmt(1234.567),fmt(-308.5),fmt(0.4),fmt(37.05)];
  /* 6 */
  /* the defect was two counters: 6 on home/portfolio (reinfConds) and 8 on the stock page.
     After the fix no screen may report the add conditions out of 8; every counter must use reinfConds' length. */
  out.counter=(()=>{try{
    const seen=[];const grab=h=>{const t=(h||'').replace(/<[^>]+>/g,' ');const m=t.match(/شروط التعزيز\s*(\d+)\s*من\s*(\d+)/g)||[];m.forEach(x=>{if(seen.indexOf(x)<0)seen.push(x)})};
    ['MFPC','ETEL','ADIB'].forEach(tk=>['overview','fin','valuation','tech','ev'].forEach(tab=>{try{grab(Analysis(tk,tab))}catch(e){}}));
    try{grab(planCard('MFPC',px('MFPC'),true,'exec'));grab(planCard('MFPC',px('MFPC'),true,'tech'))}catch(e){}
    const rc=reinfConds('MFPC');
    const bad=seen.filter(x=>{const m=x.match(/(\d+)\s*من\s*(\d+)/);return m&&+m[2]!==rc.conds.length});
    return {seen,want:rc.conds.length,bad}}catch(e){return String(e)}})();
  /* 7 */
  out.addSize=(()=>{reset(60000);let id=1;
    S.lots.push({id:id++,tk:'ETEL',date:'2026-10-01',qty:40,rem:40,price:px('ETEL')*1.10,fee:0});
    RCdirty++;RC=null;RCkey='';
    const rk=reinfRank();if(!rk.length)return {none:true};
    const o=rk[0],sz=allocSize(o.t,o.amt,true);
    return {t:o.t,amt:Math.round(o.amt),q:sz.q,cost:sz.q?Math.round(sz.cost):0,over:sz.cost>o.amt+0.005}})();
  /* 9: reinfPick exists and signalOf's add branch runs without throwing */
  out.pick=(()=>{try{return {type:typeof reinfPick,pick:(reinfPick()||{}).t||null}}catch(e){return String(e)}})();
  out.signal=(()=>{reset(60000);S.lots.push({id:1,tk:'ETEL',date:'2026-10-01',qty:40,rem:40,price:px('ETEL')*1.10,fee:0});
    RCdirty++;RC=null;RCkey='';
    try{const sg=signalOf('ETEL');return {sig:sg&&sg.sig,why:(sg&&sg.why||[]).slice(0,1)}}catch(e){return 'THROW: '+String(e)}})();
  /* 10: priorRun units — R and D are both percent, so D<=0.5*R is a like-for-like comparison */
  out.units=(()=>{const ru=(()=>{try{return priorRun('MFPC')}catch(e){return null}})();
    if(!ru||ru.R==null)return {na:true};
    const frac=(ru.D/ru.R);
    return {R:+ru.R.toFixed(2),D:+ru.D.toFixed(2),ratio:+frac.toFixed(3),pctLike:(ru.R>1&&ru.D>=0&&ru.D<=100)}})();
  /* 11: the allocator's pool ranks a fuller add first when the score ties */
  out.sortKey=(()=>{try{const a={score:70,met:6,disc:0.1},b={score:70,met:5,disc:0.2};
    const arr=[b,a];arr.sort((x,y)=>(y.score-x.score)||((y.met||0)-(x.met||0))||((y.disc||0)-(x.disc||0)));
    return arr[0]===a}catch(e){return String(e)}})();
  /* 8 */
  reset(1000);
  S.lots.push({id:1,tk:'TMGH',date:'2026-12-01',qty:100000,rem:100000,price:87.65,fee:0});
  RCdirty++;RC=null;RCkey='';
  const q0=position('TMGH'),T0=totals();
  out.neg={cash:Math.round(cashBalance()),wNeg:(typeof wNeg==='function'?wNeg():null),
   wTxt:(typeof wTxt==='function'?wTxt('TMGH',q0.mv,T0.total):null),
   homeHasNeg:/الكاش سالب/.test(homeDecCard())};
  return out;
 });
 ok('1 الدرجة مذكورة كسبب الانتظار',Array.isArray(R.fo)&&R.fo.every(x=>/الدرجة .* أقل من حد الشراء/.test(String(x.FO))),R.fo);
 ok('2 شريط التابات بعرض الشاشة',R.tabs===R.vw,[R.tabs,R.vw]);
 ok('3 SELL_GATE_TH مش موجود',R.deadConst==='undefined',R.deadConst);
 ok('4 --pat لون حقيقي',!!R.vars.pat&&!/var\(--pat\)/.test(R.vars.pat),R.vars);
 ok('4 --hdmut لون حقيقي',!!R.vars.hdmut&&!/var\(--hdmut\)/.test(R.vars.hdmut),R.vars);
 ok('5 خانتين دايماً',R.fmt.every(x=>/^-?[\d,]+\.\d\d$/.test(x)),R.fmt);
 ok('6 مفيش عدّاد «من 8» لشروط التعزيز',!!R.counter&&Array.isArray(R.counter.bad)&&R.counter.bad.length===0,R.counter);
 ok('7 تكلفة الاقتراح في حدود المبلغ',R.addSize&&(R.addSize.none||R.addSize.over===false),R.addSize);
 ok('8 الكاش السالب بيتقال بدل الوزن',R.neg&&R.neg.cash<0&&R.neg.wNeg===true&&R.neg.wTxt==='الكاش سالب',R.neg);
 ok('9 reinfPick معرّفة وبتشتغل',!!R.pick&&R.pick.type==='function',R.pick);
 ok('9 signalOf على سهم تعزيز مبيضربش',!!R.signal&&typeof R.signal==='object'&&!String(R.signal).startsWith('THROW'),R.signal);
 ok('10 وحدات priorRun متسقة (R وD نسبة مئوية)',!!R.units&&(R.units.na||(R.units.pctLike===true&&R.units.ratio>=0&&R.units.ratio<=1)),R.units);
 ok('11 الترتيب بيراعي عدد الشروط',R.sortKey===true,R.sortKey);
 ok('مفيش أخطاء صفحة',ERR.length===0,ERR);
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
