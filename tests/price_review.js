/* بوابة المراجعة على السعر (قرار أحمد 9 ديسمبر 2026):
   1) مراجعة إلزامية عند خسارة 1000 ج.م للسهم أو هبوط 15% تحت متوسط التكلفة بعد التوزيعات أو كسر مؤكد.
   2) كل مراجعة تتقفل: احتفاظ بسبب + موعد جاي، أو تقليل، أو خروج. المفتوحة بلا قرار تظهر ناقصة.
   3) القيمة العادلة تدخل قرار البيع، ولازم تكون على أحدث فترة: القديمة تأجّل القرار.
   الاختبار بيشتغل على بيانات التطبيق نفسها (الـ32 سهم) وبيدّعي مركز مملوك مؤقت للسهم اللي بيختبره. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require('/tmp/node_modules/puppeteer-core');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/javascript'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(path.join(__dirname,'..'),9696);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:9696/index.html');await sleep(11000);
 const out=await p.evaluate(()=>{
  const A=[],D={};
  const ok=(c,m)=>A.push((c?'PASS ':'FAIL ')+m);
  S.settings.sellGate='yoy';S.settings.sellMode='need';
  const tk='ADIB',P=px(tk);
  const setLot=px0=>{S.lots=[{tk:tk,rem:100,qty:100,date:'2026-11-02',price:px0,fee:0}];RCdirty++;};
  setLot(P/0.85);let pr=priceReview(tk);
  ok(pr.need&&pr.reasons.some(r=>r.k==='drop'),'هبوط 15% تحت متوسط التكلفة بعد التوزيعات = مراجعة');
  setLot(P/0.851);pr=priceReview(tk);
  ok(!pr.reasons.some(r=>r.k==='drop'),'هبوط 14.9% مش مراجعة');
  setLot(P+10);pr=priceReview(tk);
  ok(pr.reasons.some(r=>r.k==='loss'),'خسارة 1000 ج.م على المركز = مراجعة');
  setLot(P+9);pr=priceReview(tk);
  ok(!pr.reasons.some(r=>r.k==='loss'),'خسارة 900 ج.م على المركز مش مراجعة');
  setLot(P/0.80);pr=priceReview(tk);
  let ro=revOpen(tk);
  ok(ro.active&&ro.missing,'مراجعة مفتوحة بلا قرار = ناقصة');
  S.revlog=[];revSave(tk,'kept','الشركة كويسة والكسر مؤقت','2026-12-20');
  ro=revOpen(tk);
  ok(ro.active&&!ro.missing&&!ro.reopened&&ro.dec.status==='kept','احتفاظ بسبب وموعد = المراجعة اتقفلت');
  S.revlog=[];revSave(tk,'kept','سبب','2026-12-01');
  ro=revOpen(tk);
  ok(ro.reopened&&ro.due,'موعد المراجعة اللي فات = مراجعة جديدة');
  S.revlog=[];revSave(tk,'exited','خروج كامل','');
  ro=revOpen(tk);
  ok(ro.active&&!ro.missing&&!ro.reopened,'الخروج يقفل المراجعة');
  S.revlog=[];S.lots=[];RCdirty++;
  // سهم اتباع بالكامل مايفضلش في المراجعات
  setLot(P/0.80);S.revlog=[];const openBefore=revOpen(tk).active;
  S.lots=[{tk:tk,rem:0,qty:100,date:'2026-11-02',price:P/0.80,fee:0}];RCdirty++;
  ok(openBefore&&!revOpen(tk).active&&owned().indexOf(tk)<0,'السهم اللي اتباع بالكامل بيخرج من المراجعات');
  S.lots=[];S.revlog=[];RCdirty++;
  const names=RAW.map(x=>x[0]);
  const fresh=[],stale=[],flagged=[],sell=[],rev=[],old=[];
  names.forEach(t=>{
   const f=fvFresh(t);
   if(f.value==null)stale.push(t);else if(f.stale)stale.push(t+'@'+(f.asOf||'—'));else fresh.push(t);
   const d=deterFlag(t);if(d.flag)flagged.push(t);
   S.lots=[{tk:t,rem:100,qty:100,date:'2026-11-02',price:px(t)*0.99,fee:0}];RCdirty++;
   const g=sellGateApply(t,'احتفاظ');
   if(g.why==='fv')sell.push(t+' '+fmt(px(t))+'>=FV '+fmt(f.value));
   else if(g.why==='fvbelow')rev.push(t+' '+fmt(px(t))+'<FV '+fmt(f.value));
   else if(g.why==='fvold'||g.why==='fvnofv')old.push(t);
   S.lots=[];RCdirty++;
  });
  flagged.forEach(t=>{
   const f=fvFresh(t),g=(()=>{S.lots=[{tk:t,rem:100,qty:100,date:'2026-11-02',price:px(t)*0.99,fee:0}];RCdirty++;const r=sellGateApply(t,'احتفاظ');S.lots=[];RCdirty++;return r})();
   if(f.stale)ok(g.v!=='بيع'&&(g.why==='fvold'||g.why==='fvnofv'),'قيمة عادلة قديمة = مفيش بيع ('+t+')');
   else ok((g.why==='fv')===(px(t)>=f.value),'قيمة عادلة جديدة = المقارنة بالسعر ('+t+')');
   ok(g.v!=='احتفاظ','تدهور مؤكد = مفيش احتفاظ ('+t+' -> '+g.v+')');
  });
  D.counts={fresh:fresh.length,stale:stale.length,flagged:flagged.length,sell:sell.length,rev:rev.length,old:old.length};
  D.fresh=fresh;D.stale=stale;D.flagged=flagged;D.sell=sell;D.rev=rev;D.old=old;
  S.lots=[];RCdirty++;
  return {A,D};
 });
 await b.close();sv.close();
 out.A.forEach(l=>console.log(l));
 console.log(JSON.stringify(out.D,null,1));
 if(errs.length){console.log('PAGEERRORS',errs.slice(0,2));process.exitCode=1}
 if(out.A.some(l=>l.startsWith('FAIL')))process.exitCode=1;
})();
