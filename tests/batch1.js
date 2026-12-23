/* batch1.js — permanent test for the 13 Dec 2026 critical-fix batch (items 1-8).
   Run from the repo root:  node tests/batch1.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   Every assertion is the before/after proof for one defect: on the pre-fix file each one fails.
     1  the allocator never offers money to a position whose six add conditions are not met
     2  no stock gets an entry order while the cash/size gate g[10] is 0 (FX gate set = hard gate set)
     3  «تدهور مؤكد» (degBlock) is never set for a stock the sell gate turned into «مراجعة»
        (two directions or a non-recurring item)
     4  entry condition 5 uses the stock's real noise (median range, 60 sessions), not a flat 2%
     5  a stock whose own last bar is older than the market is stale: blocked, priceAge > limit
     6  «معلق: راجع البيانات» stays «معلق» in decSix instead of turning into «مراجعة»
     7  the dead-return alert is not switched off by a dividend (a dividend explains nothing about a fall)
     8  the total score divides by the full weight sum (100); a missing component scores zero */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9169);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const ERR=[];p.on('pageerror',e=>ERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<60;i++){await sleep(400);const d=await p.evaluate(()=>!!window.DGATE_OK);if(d)break}
 await sleep(1200);
 const R=await p.evaluate(()=>{
  const out={};
  const reset=cash=>{S.lots.length=0;(S.cash||[]).length=0;S.sells=[];S.revlog=[];S.settings.cap={sav:6006,mon:2000};
    if(cash)S.cash.push({date:'2026-06-01',type:'إيداع',amt:cash});RCdirty++;RC=null;RCkey=''};
  /* 1: five positions bought 12% above the current price */
  reset(80000);let id=1;
  ['EGAL','ORWE','MFPC','ADIB','JUFO'].forEach(t=>{const q=Math.max(1,Math.floor(3000/px(t)));S.lots.push({id:id++,tk:t,date:'2026-06-01',qty:q,rem:q,price:px(t)*1.12,fee:0})});
  RCdirty++;RC=null;RCkey='';
  out.adds=(()=>{try{return allocAdds().map(a=>{const rc=reinfConds(a.t),ex=execAction(a.t);
    return {t:a.t,condsOk:!!(rc&&rc.ok),exec:ex&&ex.act}}) }catch(e){return String(e)}})();
  out.addsPlan=(()=>{try{return allocPlan().rows.filter(r=>r.kind==='add'&&r.q>0).map(r=>({t:r.t,condsOk:!!(reinfConds(r.t)||{}).ok}))}catch(e){return String(e)}})();
  /* 2: GA set while g[10] is 0, across cash levels */
  out.fx=[];
  [500,900,2000,2631,3000,5000,80000].forEach(cash=>{reset(cash);const rc=getRC();
    RAW.map(r=>r[0]).forEach(t=>{const x=rc[t];if(x&&x.g&&x.GA&&x.g[10]===0)out.fx.push(t+'@'+cash)})});
  /* 3: degBlock vs the sell gate */
  reset(0);const rc3=getRC();out.deg=[];
  RAW.map(r=>r[0]).forEach(t=>{const x=rc3[t];if(!x)return;
    let sg=null;try{sg=sellGateApply(t,x.dec)}catch(e){}
    const why=sg&&sg.why;
    const should=!!(x.degBlock);
    const converted=(why==='divergence'||why==='nrec');
    if(should&&converted)out.deg.push(t+':'+why)});
  /* 4: condition 5 on real noise */
  out.g5=[];
  RAW.map(r=>r[0]).forEach(t=>{const x=rc3[t];if(!x||!x.g||!x.lv)return;const D=px(t),TS=x.lv.TS;
    if(!(D>0)||TS==null||!isN(x.lv.RR)||!isN(x.lv.rrE))return;
    const nz=noisePct(t),ap=atrPct(t),pct=(nz!=null&&nz>0)?nz:(ap||2);
    const want=((D-TS)<0.5*(D*pct/100))?2:(x.lv.RR>=x.lv.rrE?1:0);
    if(x.g[5]!==want)out.g5.push({t,got:x.g[5],want,pct:+pct.toFixed(2)})});
  /* 5 + 6: a stock whose own last bar is 31 sessions old */
  reset(0);
  const etel=(S.hist['ETEL']||[]).slice();
  S.hist['ETEL']=etel.filter(z=>z.d<='2026-10-29');RCdirty++;RC=null;RCkey='';
  const r5=getRC()['ETEL'];
  out.stale=r5?{priceAge:r5.priceAge,blocked:r5.blocked,dec:r5.dec,blk:r5.blk,
    d6:(()=>{try{return decSix('ETEL').t}catch(e){return String(e)}})()}:null;
  S.hist['ETEL']=etel;RCdirty++;RC=null;RCkey='';
  /* 7: a dividend must not switch the alert off */
  out.deadEv={dividend:/توزيع/.test(String(DEAD_EV)),bonus:/منحة/.test(String(DEAD_EV)),merger:/دمج/.test(String(DEAD_EV))};
  out.deadDivCase=(()=>{const ev=[['OLFI','توزيع نقدي','2026-09-24',0.5]];return ev.filter(deadEvExcl).length})();
  /* 8 (بعد قرار أحمد 14 ديسمبر 2026): رقمين بقصد —
     x.J  = درجة العرض، بتتطبع على الأوزان المتاحة (المكوّن الغائب مش بيخصم منها).
     x.Jr = درجة الترتيب، على 100 كاملة (الغائب صفر) — عشان السهم ناقص التقييم ماياخدش
            أفضلية من التطبيع. الفرضية اللي كان بيحميها الاختبار القديم («نقص البيانات
            مايرفعش سهم فوق أقرانه») بقت مفروضة على Jr بدل J. */
  out.j=[];out.jr=[];out.jrNoAdv=[];
  const W=CF.wt.reduce((a,b)=>a+b,0);
  RAW.map(r=>r[0]).forEach(t=>{const x=rc3[t];if(!x||!isN(x.Jr))return;
    const H=isN(x.H)?x.H:0;
    const want=(CF.wt[0]*x.F+CF.wt[1]*x.G+CF.wt[3]*x.I+CF.wt[2]*H)/W;
    if(Math.abs(want-x.Jr)>0.01)out.jr.push({t,Jr:+x.Jr.toFixed(2),want:+want.toFixed(2)});
    if(!isN(x.H)){
      const Wav=(isN(x.F)?CF.wt[0]:0)+(isN(x.G)?CF.wt[1]:0)+(isN(x.I)?CF.wt[3]:0);
      const wantD=(CF.wt[0]*x.F+CF.wt[1]*x.G+CF.wt[3]*x.I)/(Wav||1);
      if(Math.abs(wantD-x.J)>0.01)out.j.push({t,J:+x.J.toFixed(2),want:+wantD.toFixed(2)});
      if(!(x.Jr<x.J))out.jrNoAdv.push({t,Jr:+x.Jr.toFixed(2),J:+x.J.toFixed(2)});
    }});
  out.jDenom=W;
  return out;
 });
 ok('1 كل اللي الموزّع بيرشحه شروطه الستة مكتملة',Array.isArray(R.adds)&&R.adds.length>0&&R.adds.every(a=>a.condsOk),R.adds);
 ok('1 ومفيش واحد منهم «موقوف» على كارته',Array.isArray(R.adds)&&R.adds.every(a=>!/^موقوف/.test(String(a.exec))),R.adds);
 ok('1 الموزّع مش بيخصّص لسهم شروطه ناقصة',Array.isArray(R.addsPlan)&&R.addsPlan.every(a=>a.condsOk),R.addsPlan);
 ok('2 مفيش أمر دخول وبوابة الكاش صفر',R.fx.length===0,R.fx);
 ok('3 مفيش «تدهور مؤكد» على سهم البوابة حوّلته مراجعة',R.deg.length===0,R.deg);
 ok('4 شرط 5 على الضجيج الحقيقي',R.g5.length===0,R.g5);
 ok('5 سهم ورا السوق بيتعلم قديم ومعلّق',!!R.stale&&R.stale.priceAge>1&&R.stale.blocked===true,R.stale);
 ok('5 والقرار «معلق: راجع البيانات»',!!R.stale&&/^معلق/.test(String(R.stale.dec)),R.stale&&R.stale.dec);
 /* قرار 14 ديسمبر 2026 (D6): decSix بقى بيعرض نص الحالة زي ما هو (t=an) بدل ما يقطعها لكلمة «معلق»
   عشان السبب يفضل ظاهر جنب الكلمة. الضمان المطلوب: تفضل «معلق» ومتتحولش «مراجعة». */
 ok('6 وdecSix بيفضل «معلق»',!!R.stale&&/^معلق/.test(String(R.stale.d6)),R.stale&&R.stale.d6);
 ok('7 التوزيع مش استثناء في التنبيه',R.deadEv.dividend===false,R.deadEv);
 ok('7 والمنحة والدمج لسه استثناء',R.deadEv.bonus===true&&R.deadEv.merger===true,R.deadEv);
 ok('7 حدث توزيع مش بيستثني سهم',R.deadDivCase===0,R.deadDivCase);
 ok('8 مجموع الأوزان 100',R.jDenom===100,R.jDenom);
 ok('8 درجة العرض على الأوزان المتاحة',R.j.length===0,R.j);
 ok('8 درجة الترتيب على 100 كاملة (الغائب صفر)',R.jr.length===0,R.jr);
 ok('8 ناقص التقييم ماياخدش أفضلية من التطبيع (Jr < J)',R.jrNoAdv.length===0,R.jrNoAdv);
 ok('مفيش أخطاء صفحة',ERR.length===0,ERR);
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
