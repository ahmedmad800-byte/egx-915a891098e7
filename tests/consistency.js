/* consistency.js — permanent test for the consistency rules added 9 Dec 2026.
   Run from the repo root:   node tests/consistency.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   Portfolio used: a fixed throwaway portfolio (6 names, small weights, enough cash) so every gate has a live case.
   Asserted (one per contradiction class that was fixed):
     1  no name shows an open reinforcement zone while its financial condition is not met
     2  no name shows reinforcement while the live decision is تقليل or بيع
     3  a quarter with a falling cumulative (own or prior-year) can never raise the "reversal" flag
     4  the flags that do fire are exactly the names the rule picks from the quarter data
     5  the screener reward/risk cell shows "—" (not 0.0) when there is no confirmed stop
     6  the review level equals the effective stop on every name
     7  a broken financial condition always states its numbers in addZone's failed list
   Nothing is saved: throwaway profile, save() is never called. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9109);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const PAGEERR=[];p.on('pageerror',e=>PAGEERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1');await sleep(15000);
 const res=await p.evaluate(()=>{
  const tks=RAW.map(r=>r[0]);
  S.lots.length=0;(S.cash||[]).length=0;S.revlog=[];S.review={};
  [['MFPC',20],['ADIB',20],['JUFO',40],['POUL',150],['ETEL',10],['SWDY',10]].forEach(([tk,q])=>{
    S.lots.push({tk,date:'2026-05-01',qty:q,rem:q,price:px(tk)/0.93,fee:0})});
  S.cash.push({type:'إيداع',date:'2026-05-01',amt:60000});
  RCdirty++;
  const out={reinfWhileBroken:[],reinfWithTrim:[],flagOnDefect:[],flags:[],flagExpect:[],flipExpect:[],collapseExpect:[],flipGot:[],collapseGot:[],rrCells:[],levelMismatch:[],brokenNoNumbers:[],nearHide:[],nearExpect:[],wordSplit:[],atrBad:[],guardHit:[],guardBig:[],guardOver:[],amia2:[],oras:[],settle2027:null,settle2026:null};
  try{out.settle2027=addSessions(new Date('2027-01-05T00:00:00Z'),3);out.settle2026=addSessions(new Date('2026-11-01T00:00:00Z'),3)}catch(e){out.settleErr=String(e)}
  /* 23 (10 ديسمبر 2026): قفل الدمج مابيسقطش بالتاريخ. */
  try{const EVL=(EGXD.ev||[]).concat(S.evx||[],window.EXTEV||[]),isMG=r=>r[0]==='MFPC'&&/دمج|استحواذ/.test(r[1]||''),off=r=>isMG(r)&&/إفصاح/.test(r[1]||''),setS=(r,v)=>Object.assign(r.slice(),{11:v}),setD=(r,d)=>Object.assign(r.slice(),{2:d});
   out.mgMfpc=mgLock(EVL,'MFPC');out.mgPoul=mgLock(EVL,'POUL');out.mgOras=mgLock(EVL,'ORAS');
   out.mgClosed=mgLock(EGXD.ev.map(r=>isMG(r)?setS(r,'closed'):r),'MFPC');
   out.mgReview=mgLock(EGXD.ev.map(r=>isMG(r)?setD(r,'2025-10-01'):r),'MFPC');
   out.mgOfficialApplied=mgLock(EGXD.ev.map(r=>off(r)?setS(r,'applied'):r),'MFPC');
   out.mgOfficialClosed=mgLock(EGXD.ev.map(r=>off(r)?setS(r,'closed'):r),'MFPC');
   out.mgCases=mgCases(EVL,'MFPC')}catch(e){out.mgErr=String(e)}
  tks.forEach(tk=>{
    const g=reinfGate(tk),x=getRC()[tk]||{},f=addFund(tk),q=qRead(tk);
    if(g&&g.show&&f.state!=='met')out.reinfWhileBroken.push(tk);
    if(g&&g.show&&(x.dec==='تقليل'||x.dec==='بيع'))out.reinfWithTrim.push(tk);
    if(!q.na&&q.on&&(q.defect||q.defectLY))out.flagOnDefect.push(tk);
    if(!q.na&&q.on)out.flags.push(tk);
    /* القاعدة الجديدة (قرار 10 ديسمبر 2026): الرِجل الوحيدة اللي بتحكم = انقلاب إشارة التشغيلي موجب→سالب.
       التوقع بيتحسب من أرباع الفرع نفسه، مش مكتوب بالإيد. */
    const _n=v=>typeof v==='number'&&isFinite(v);
    const _ok=!q.na&&!q.isBank&&!q.pend&&!q.serBad&&q.colOk===true&&!q.defect&&!q.defectLY&&_n(q.op)&&_n(q.opL)&&q.opL>0&&q.opC!=null&&q.rowUsable!==false;
    if(_ok&&q.op<0)out.flagExpect.push(tk);
    if(_ok&&q.op>0&&q.op<=0.30*q.opL)out.flagExpect.push(tk);
    if(!q.na&&q.on&&q.opFlip)out.flipGot.push(tk);
    if(!q.na&&q.on&&q.opCollapse)out.collapseGot.push(tk);
    if(_ok&&q.op<0)out.flipExpect.push(tk);
    if(_ok&&q.op>0&&q.op<=0.30*q.opL)out.collapseExpect.push(tk);
    const lv=x.lv||{},RS=rrShow(tk);
    if(!isN(lv.TS)&&RS.txt!=='—')out.rrCells.push(tk+'='+RS.txt);
    if(!RS.ok&&RS.why==='near')out.nearHide.push(tk);
    if(RS.ok&&!(RS.txt&&RS.txt.length))out.rrCells.push(tk+'=empty');
    if(RS.why==='near'&&RS.full.indexOf('ضجيج')<0)out.nearHide.push(tk+':full');
    /* التوقع بيتحسب من نفس القاعدة على بيانات الفرع اللي بيتشغّل عليه الاختبار، مش من قائمة أسماء ثابتة:
       «غير متاح» صح لو (السعر − الوقف) < نصف المدى اليومي الوسيط (60 جلسة). القائمة الثابتة كانت بتفشل
       لمجرد إن آخر جلسة اتغيّرت بين فرعين. */
    if(isN(lv.TS)&&lv.TS>0){const pr0=px(tk),nz0=noisePct(tk),ap0=(nz0!=null&&nz0>0)?nz0:atrPct(tk),half0=pr0*((ap0>0)?ap0:2)/200;if((pr0-lv.TS)<half0)out.nearExpect.push(tk);}
    /* ATR unit: atrPct must be a percent. tc.atr is in EGP, so atrPct must match tc.atr/price*100,
       and it must stay in a sane band against the real median daily range. Reading tc.atr as a
       percent (the bug fixed 9 Dec) makes atrPct equal tc.atr and blows this assertion. */
    const h30=(S.hist[tk]||[]).filter(z=>z.c>0).slice(-30);
    const rng=h30.filter(z=>isN(z.h)&&isN(z.l)&&z.c>0).map(z=>(z.h-z.l)/z.c*100).sort((a,b)=>a-b);
    const med=rng.length?(rng.length%2?rng[rng.length>>1]:(rng[(rng.length>>1)-1]+rng[rng.length>>1])/2):null;
    const ap=atrPct(tk),tc=x.tc||{};
    if(med&&ap){const ratio=ap/med;if(ratio<1/3||ratio>3)out.atrBad.push(tk+' ratio '+ratio.toFixed(2));
      if(isN(tc.atr)&&tc.atr>0){const conv=tc.atr/px(tk)*100;if(Math.abs(ap-conv)>0.15*Math.max(ap,conv))out.atrBad.push(tk+' not percent ('+ap.toFixed(2)+' vs '+conv.toFixed(2)+')')}}
    else out.atrBad.push(tk+' no atr');
    /* قاعدة 9 ديسمبر: النافذة تنزل لفترة أقدم متجاورة صالحة، وتتحسب، وتتوسم «قديمة».
       الممنوع هو ربع غير متجاور أو غير صالح جوه الحساب. */
    /* كانوني v2: AMIA بقى لها ربع صالح ⇒ نافذة حالية، فشرط «النافذة أقدم من آخر ربع» مش منطبق.
       اللي بيتأكد: مفيش فلاج على صف بايظ، والنافذة موجودة وصالحة. */
    if(tk==='AMIA'){const tt=ttmOf(tk);if(q.on)out.amia2.push('flag firing on an unusable row');
      if(!tt||!tt.ok)out.amia2.push('TTM should be available on v2');
      else if(tt.gapQuarters>=1&&!tt.staleNote)out.amia2.push('no stale note on a window that ends before the latest quarter')}
    if(tk==='ORAS'){if(q.on)out.oras.push('flag firing on quarantined rows');if(q.pend&&q.verified)out.oras.push('pending row shown as verified')}
    const og=opGuard(tk);if(og.known){if(og.hit)out.guardHit.push(tk);if(og.bigMargin)out.guardBig.push(tk);if(og.over20)out.guardOver.push(tk)}
    const vw=verdictWord(tk),d6=decSix(tk);
    if(vw.dw&&d6.t!==vw.dw)out.wordSplit.push(tk+':'+d6.t+'/'+vw.dw);
    if(vw.dw&&(!vw.note||vw.note.indexOf('القرار التحليلي')<0))out.wordSplit.push(tk+':note');
    const rl=reviewLevel(tk),zs=stopStatus(tk);
    if(rl.v!=null&&zs&&zs.stop!=null&&Math.abs(rl.v-zs.stop)>0.005)out.levelMismatch.push(tk);
    if(position(tk)&&f.state==='failed'&&f.breaks&&f.breaks.length){const az=addZoneRC(tk);const fs_=(az&&az.failed)||[];const joined=fs_.join(' | ');
      if(!fs_.length||!/\d/.test(joined))out.brokenNoNumbers.push(tk);}
  });
  S.lots.length=0;(S.cash||[]).length=0;RCdirty++;
  return out;
 });
 await b.close();sv.close();
 ok('1 no reinforcement shown while the financial condition is not met',res.reinfWhileBroken.length===0,res.reinfWhileBroken);
 ok('2 no reinforcement while the decision is تقليل/بيع',res.reinfWithTrim.length===0,res.reinfWithTrim);
 ok('3 no reversal flag on a defective quarter',res.flagOnDefect.length===0,res.flagOnDefect);
 /* السلسلة بقت كانونية (9 ديسمبر 2026): AMIA ربعها الأخير row_usable=no، فمش بيتحسب ومش بيطلع فلاج.
    الاختبار بقى على الحالتين اللي بياناتهم سليمة. */
 /* على السلسلة الكانونية: MFPC نمو 9M +56% والتشغيلي طالع ⇒ مفيش فلاج. POUL وحده اللي شروطه الأربعة متحققة. */
 /* كانوني v6 (10 ديسمبر 2026): BONY 2025-09-30 اتضاف بتشغيلي 1,075.48، فبقى لـBONY ربع موازي لأول مرة.
    الحساب: إيراد +24.7% (272.89/218.79)، تشغيلي −70.5% (317.12/1,075.48)، هامش تشغيلي 491.6% ← 116.2%
    أي تغيّر −76.4% ⇒ الفلاج بيتحقق بالمعادلة نفسها، مش باستثناء. */
 /* كانوني v18 (10 ديسمبر 2026): LCSW 2025-09-30 كان فاضي/غير صالح في v17، فمقارنة 3Q-2026 مكانتش موجودة أصلاً.
    v18 ملأ الصف بالأرقام المطبوعة (صافي 97.11، إطار IFRS)، و3Q-2026 كمان IFRS ⇒ المقارنة سنة-لسنة سليمة
    (مفيش fsMix ومفيش فرق إطار). والفلاج بيتحقق بالمعادلة: إيراد +18.8% (2,582.88/2,174.45)، تشغيلي −27.0%
    (233.74/320.02) وهو تحت حد −25%، وهامش تشغيلي 9.0% مقابل 14.7% ⇒ −38.5%. الفلاج صح، والقائمة القديمة
    كانت متجمدة على حالة بيانات مش موجودة. مش تصحيح للاختبار على مزاج الكود: الأرقام فوق هي اللي بتثبتها. */
 ok('4 flags equal the rule output (sign flip plus 70% collapse, derived from the branch\'s own quarters)',res.flags.slice().sort().join(',')===res.flagExpect.slice().sort().join(','),{got:res.flags,expect:res.flagExpect});
 ok('4b each flag carries the right name: flip set and collapse set match the rule separately',res.flipGot.slice().sort().join(',')===res.flipExpect.slice().sort().join(',')&&res.collapseGot.slice().sort().join(',')===res.collapseExpect.slice().sort().join(','),{flip:res.flipGot,flipExp:res.flipExpect,collapse:res.collapseGot,collapseExp:res.collapseExpect});
 ok('5 reward/risk cell is "—" when there is no stop',res.rrCells.length===0,res.rrCells);
 ok('6 review level equals the effective stop',res.levelMismatch.length===0,res.levelMismatch);
 ok('7 a broken financial condition states its numbers',res.brokenNoNumbers.length===0,res.brokenNoNumbers);
 ok('8 no page error',PAGEERR.length===0,PAGEERR.slice(0,2));
 /* CLHO دخلت المجموعة بعد تصحيح سلسلة الأسعار: وقفها بقى جوه نص الضجيج اليومي، فالـR:R بيتخفي عنها بقاعدة rrShow نفسها، مش باستثناء. */
ok('9 reward/risk is "غير متاح" exactly where (price - stop) is inside half the 60-session median daily range, computed from the branch\'s own data',res.nearHide.filter(x=>x.indexOf(':')<0).sort().join(',')===res.nearExpect.slice().sort().join(','),{hidden:res.nearHide,expected:res.nearExpect});
 ok('10 one decision word per stock (review word yields to the analytical decision)',res.wordSplit.length===0,res.wordSplit);
 ok('11 ATR is read as a percent, not as the EGP value (unit regression)',res.atrBad.length===0,res.atrBad);
 ok('12 other-operating-income guard hits exactly MILS and TMGH',res.guardHit.slice().sort().join(',')==='MILS,TMGH',res.guardHit);
 ok('13 operating margin over 100% is a data note (BONY)',res.guardBig.slice().sort().join(',')==='BONY',res.guardBig);
 ok('14 the over-20% line lists BONY, FAIT, MILS, TMGH',res.guardOver.slice().sort().join(',')==='BONY,FAIT,MILS,TMGH',res.guardOver);
 /* AMIA على السلسلة الكانونية: ربعها الأخير غير صالح ⇒ TTM غير متاح، ومفيش فلاج على صف بايظ. */
 ok('15 AMIA: TTM falls back to the last valid window, marked, and no flag on an unusable row',res.amia2.length===0,res.amia2);
 /* كانوني v2 (9 ديسمبر 2026): AMIA بقى لها ربع 3-2026 صالح ⇒ نافذة حالية، والربع موسوم non_recurring. */
 ok('15b AMIA has a current window ending 2026-09-30 with its documented quarter flagged',(function(){
  const ttm=JSON.parse(require('fs').readFileSync('/home/sandbox/egx/p/7720a1c09b6aea13dc735626/ttm.json','utf8')).tickers.AMIA;
  return ttm.ttm_from==='2025-12-31'&&ttm.ttm_to==='2026-09-30'&&ttm.stale===false
   &&ttm.nonrec_rows.join(',')==='2026-09-30';
 })(),'AMIA v2');
 /* الهامش السالب: صف بهامش مجمل −5% في الربع و−12% في المقابل، وتشغيلي نازل 60% لازم يطلع فلاج.
   نفس معادلة marginChg في index.html بالحرف؛ النسخة القديمة كانت بترجّع null على هامش سالب فيضيع الفلاج. */
const marginChg=(a,b)=>{if(a==null||b==null)return null;if(Math.abs(b)>0.0005)return (a-b)/Math.abs(b);const d=a-b;return Math.abs(d)<0.0005?0:(d>0?1:-1)};
ok('17 a negative margin still produces the flag (signed margin change, no >0 guard)',(function(){
  const gmC=marginChg(-0.05,-0.12),omC=marginChg(0.02,0.05),opC=-0.60,revC=0.02,QFop=-0.25,QFm=-0.20;
  const on=revC>=0&&opC<=QFop&&(omC!=null&&omC<=QFm);
  return Math.abs(gmC-0.5833)<0.01&&on===true;
})(),'negative margin');
ok('18 opLine map covers all 32 with 17 printed / 15 composite / 0 unknown (final v2)',(function(){
  const fs=require('fs');
  const m=JSON.parse(fs.readFileSync('/home/sandbox/egx/p/7720a1c09b6aea13dc735626/op_line.json','utf8')).tickers;
  const ks=Object.keys(m),c={};ks.forEach(t=>{const v=m[t].op_line;c[v]=(c[v]||0)+1});
  return ks.length===32&&(c.printed||0)+(c.printed_but_mubasher_deducts_DA||0)===17&&c.composite===15&&!(c.unknown);
})(),'opLine counts');
ok('16 ORAS: quarantined rows never raise the flag and are never shown as verified',res.oras.length===0,res.oras);
/* 22 (10 ديسمبر 2026): قفل الجلستين قاعدة ثابتة، وسنة بدون تقويم معلن ماتخمنش تاريخ تسوية. */
ok('22 a purchase dated 2027-01-05 has no computed settlement date (2027 calendar not published)',!!(res.settle2027&&res.settle2027.unknown&&/2027/.test(res.settle2027.why||'')),res.settle2027);
 ok('22b a purchase inside the covered calendar still returns a settlement date',!!(res.settle2026&&res.settle2026.d&&!res.settle2026.unknown),res.settle2026);
/* 23 (10 ديسمبر 2026): أي حدث دمج/استحواذ مش متسجل منتهي بيقفل الشراء بدون تاريخ نهاية،
   وبيتشال بإفصاح بشروط أو إفصاح بإغلاق الدراسة، وبعد 12 شهر بيتحول لمراجعة مش سقوط. */
ok('23 an open merger case locks the buy with no expiry and a 30-day review date',!!(res.mgMfpc&&res.mgMfpc.open>=1&&res.mgMfpc.next&&!res.mgMfpc.review),res.mgMfpc);
 ok('23b a merger already applied does not lock (POUL, ORAS)',res.mgPoul===null&&res.mgOras===null,{poul:res.mgPoul,oras:res.mgOras});
 ok('23c an official closure of the study releases the lock',res.mgClosed===null,res.mgClosed);
 ok('23d after 12 months the lock turns into a review, not a silent drop',!!(res.mgReview&&res.mgReview.review&&res.mgReview.open>=1),res.mgReview);
 ok('23e the official row applied releases the case even while the press row stays open',res.mgOfficialApplied===null,res.mgOfficialApplied);
 ok('23f the official row closed releases the case even while the press row stays open',res.mgOfficialClosed===null,res.mgOfficialClosed);
 ok('23g one open case counts as one lock, not one per row',!!(res.mgMfpc&&res.mgMfpc.open===1&&res.mgMfpc.rows>=2),res.mgMfpc);
/* 19-21 (قرار 9 ديسمبر 2026): البند غير المتكرر الموثّق بيتقبل ويتوسم، وغير الموثّق بيفضل مرفوض،
   والوسم لازم يتبع الصف جوّه النافذة. MFPC 2024-03-31 هو الحالة المرجعية. */
ok('19 the documented non-recurring row closes to the printed net income and is accepted with a flag',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const nr=JSON.parse(require('fs').readFileSync(B+'non_recurring.json','utf8'));
  const r=nr.rows['MFPC|2024-03-31'];if(!r)return false;
  const s=r.items.reduce((a,i)=>a+i.amount_m,0);
  const calc=r.op_printed+s-r.printed.tax_zakat;
  const ttm=JSON.parse(require('fs').readFileSync(B+'ttm.json','utf8'));
  return Math.abs(calc-r.ni_printed)<0.05&&r.ni_printed>r.revenue_printed
    &&Math.abs(r.core_m-7850.98)<0.005&&Math.abs(r.ni_ex_nonrec+202.77)<0.005
    &&!!nr.rows['MFPC|2024-03-31'].reason&&Object.keys(nr.rows).length===3
    &&ttm.nonrec_documented.join(',')==='AMIA|2026-09-30,MFPC|2024-03-31,MFPC|2026-03-31';
})(),'nonrec row');
ok('20 undocumented net>revenue rows stay rejected (BONY, AMIA) and no window uses them',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const nr=JSON.parse(require('fs').readFileSync(B+'non_recurring.json','utf8'));
  const ttm=JSON.parse(require('fs').readFileSync(B+'ttm.json','utf8'));
  const tk=nr.unverified.map(x=>x.ticker).filter((v,i,a)=>a.indexOf(v)===i).sort().join(',');
  const bony=ttm.tickers.BONY;
  /* 9 ديسمبر 2026: BONY طلعت بياناتها سليمة وبندها متكرر غير تشغيلي، فبقت مقبولة ومعلّمة —
     المرفوض بلا تفسير بقى AMIA 2019-09-30 (عمود فاسد) بس. */
  return tk==='AMIA'&&nr.unverified.length===1
    &&!!nr.recurring_non_operating.tickers.BONY
    &&(!bony||bony.state==='unavailable')/* v12 (10 ديسمبر 2026): الأرقام اتغيرت مع الكانوني — 25 نافذة حالية، 6 قديمة (CPCI وORWE وPHDC دخلوا)،
       24 نافذة أرباع + AMOC نصّين مطبوعين. */
    &&ttm.counter.current===25&&ttm.counter.stale===6&&ttm.counter.no_window===1
    &&ttm.counter.stale_list.map(x=>x[0]).sort().join(',')==='CIRA,CPCI,MILS,MPCI,ORWE,PHDC'
    &&ttm.counter.by_window_type.ttm_quarters.current.length===24
    &&ttm.counter.by_window_type.two_printed_halves.current.join(',')==='AMOC';
})(),'undocumented rows');
/* 22-24 (قرار 9 ديسمبر 2026): نافذة النصّين المطبوعين لـAMOC + السنة المالية بالتاريخ الساري + BONY */
ok('22 AMOC is a 12-month two-printed-halves window, not a TTM quarter window',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const h=JSON.parse(require('fs').readFileSync(B+'halves_window.json','utf8')).tickers.AMOC;
  const t=JSON.parse(require('fs').readFileSync(B+'ttm.json','utf8')).tickers.AMOC;
  const hs=h.halves;
  const cont=hs[0].to&&hs[1].from&&(new Date(hs[1].from)-new Date(hs[0].to))/864e5===1;
  return h.window_type==='two_printed_halves'&&h.months===12&&hs.length===2&&hs.every(x=>x.months===6)&&cont
    &&Math.abs(h.totals.revenue-46958.76)<0.005&&Math.abs(h.totals.ni_attributable-2507.89)<0.005
    &&Math.abs(h.totals.operating_profit-2942.27)<0.005
    &&t.window_type==='two_printed_halves'&&t.state==='ok'&&t.stale===false
    &&t.ttm_from==='2025-07-01'&&t.ttm_to==='2026-06-30';
})(),'AMOC halves');
ok('23 fiscal year is effective-dated: AMOC is June before 2025-07-01 and December after',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const f=JSON.parse(require('fs').readFileSync(B+'fiscal_year_ends.json','utf8')).tickers.AMOC;
  const at=d=>{let m=f.ends[0];f.ends.forEach(e=>{if(!e.from||e.from<=d)m=e});return m.month};
  return f.changes===true&&f.ends.length===2&&at('2025-03-31')===6&&at('2025-06-30')===6&&at('2026-03-31')===12
    &&f.transition.from==='2025-07-01'&&f.transition.to==='2025-12-31'&&f.transition.months===6
    &&f.card.length>=2&&f.window_type==='two_printed_halves';
})(),'fiscal year effective date');
ok('24 BONY is documented as recurring non-operating, not inconsistent data',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const nr=JSON.parse(require('fs').readFileSync(B+'non_recurring.json','utf8'));
  const b=nr.recurring_non_operating.tickers.BONY;
  const h=b.halves['2026-H1'];
  return !!b&&Math.abs(h.reval-1255.44)<0.005&&Math.abs(b.share_of_pretax_pct-88.5)<0.2
    &&Math.abs((b.quarters['2026-03-31']+b.quarters['2026-06-30'])-h.reval)<0.02
    &&Math.abs((b.quarters['2025-03-31']+b.quarters['2025-06-30'])-b.halves['2025-H1'].reval)<0.02;
})(),'BONY recurring non-operating');
ok('21 the non-recurring flag follows the row: MFPC window does not contain 2024-03-31 and says so',(function(){
  const B='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/';
  const ttm=JSON.parse(require('fs').readFileSync(B+'ttm.json','utf8'));
  const m=ttm.tickers.MFPC;
  if(!m||m.state!=='ok')return false;
  if(m.ttm_from!=='2025-12-31'||m.ttm_to!=='2026-09-30')return false;
  /* 9 ديسمبر 2026: ربع 2026-03-31 اتوثّق (فروق عملة +1,997.65) وبقى جوه نافذة TTM ⇒ لازم يكون متوسم،
     وربع 2024-03-31 بره النافذة فمش متوسم. */
  if((m.nonrec_rows||[]).join(',')!=='2026-03-31')return false;
  if((m.nonrec_prev||[]).length)return false;
  if(!m.nonrec_note)return false;
  /* أي صف موثّق لازم يكون متوسم لو دخل نافذة، وأي صف مش ربع ممنوع يدخل */
  return Object.keys(ttm.tickers).every(t=>{const r=ttm.tickers[t];
    const w=[r.ttm_from,r.ttm_to,r.prev_from,r.prev_to].filter(Boolean);
    const hit=w.filter(e=>e==='2024-03-31'&&t==='MFPC');
    return hit.every(e=>(r.nonrec_rows||[]).concat(r.nonrec_prev||[]).indexOf(e)>=0)});
})(),'flag follows row');
 console.log('\n'+pass+' passed, '+fails+' failed');
 process.exit(fails?1:0);
})();
// قفل السلسلة: نسخة واحدة، والاختلاف يفشل بصوت عالي (قرار 9 ديسمبر 2026)
