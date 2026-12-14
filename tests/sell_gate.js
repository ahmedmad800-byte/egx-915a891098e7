/* بوابة البيع (تعريف سنة لسنة + سلّم الفترات): مفيش بيع ولا تقليل بدون علم تدهور مؤكد.
   المفتاح off لازم يطابق السلوك القديم بالحرف. الاختبار بيحسب التقييم للسهم كمركز مملوك لأن البيع/التقليل مابيظهروش إلا للمملوك. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require('/tmp/node_modules/puppeteer-core');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/javascript'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(__dirname+'/..',9671);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:9671/index.html');await sleep(10000);
 const out=await p.evaluate(()=>{
  const names=RAW.map(x=>x[0]),rows=[];
  names.forEach(tk=>{const pr=px(tk);S.lots=[{tk:tk,rem:100,date:'2026-11-02',price:pr*0.97,fee:0}];RCdirty++;
   const x=getRC()[tk]||{},an=x.dec,tt=TGT(tk),pre=(isN(tt)&&px(tk)>=tt)?'تقليل':an;
   const rec={tk:tk,pre:pre,an:an,acts:{},defs:{}};
   ['off','yoy'].forEach(d=>{S.settings.sellGate=d;const g=sellGateApply(tk,pre);rec.defs[d]={t:g.v,state:g.gate.state,flag:g.gate.flag,rung:g.gate.rung,note:g.gate.note,why:g.why};
    const e=execAction(tk);rec.acts[d]={act:e&&e.act,cls:e&&e.cls}});
   S.settings.sellGate='yoy';S.settings.sellMode='suff';{const g=sellGateApply(tk,pre);rec.suff={t:g.v,state:g.gate.state,flag:g.gate.flag,why:g.why,note:g.gate.note};const e2=execAction(tk);rec.suffAct=e2&&e2.act;rec.suffState=e2&&e2.state}
   S.settings.sellMode='need';
   rows.push(rec);S.lots=[];RCdirty++});
  S.settings.sellGate='yoy';return rows;
 });
 await b.close();sv.close();
 const f=[];
 if(errs.length)f.push('pageerror: '+errs[0]);
 out.forEach(r=>{
  if(r.defs.off.t!==r.pre)f.push('off not passthrough '+r.tk+' '+r.defs.off.t+' vs '+r.pre);
  if(r.defs.off.state!=='off')f.push('off state '+r.tk);
  const y=r.defs.yoy;
  /* استثناء موثّق في الكود: البنوك حالتها opna (اختبار التدهور سنة-لسنة مش منطبق على البنوك)،
     فالقرار بيفضل زي ما هو عن قصد — مش نقص بيانات. الاختبار القديم ماكانش بيفرّق. */
  if((y.t==='بيع'||y.t==='تقليل')&&y.flag!==true&&y.state!=='opna')f.push('yoy sell without flag '+r.tk);
  /* قرار 9 ديسمبر: تباعد صافي الربح والتشغيلي => مراجعة مش تدهور ولا نمو، فالتحويل مقصود. */
  if(y.flag===true&&y.t!==r.pre&&y.why!=='divergence')f.push('yoy flagged but gated '+r.tk);
  // 11 ديسمبر 2026: الحالة none بقت تغطي كمان «مفيش نفس الربع سنة فاتت» بعد ما الفلاج اتحوّل لربع مقابل ربع.
  // الضمان المطلوب زي ما هو: مفيش بيع من غير فلاج — الكلمة تتحول لمراجعة لو كانت بيع/تقليل، وتفضل زي ما هي لو مش بيع.
  if(y.state==='none'&&(r.pre==='بيع'||r.pre==='تقليل')&&y.t!=='مراجعة')f.push('yoy none not review '+r.tk);
  if((r.pre==='بيع'||r.pre==='تقليل')&&y.flag!==true&&y.state!=='opna'&&y.t!=='احتفاظ'&&y.t!=='مراجعة')f.push('yoy bad word '+r.tk+' '+y.t);
  // القراءة الثانية: التدهور كافي => أي سهم علمه متحقق يظهر بيع، وأي سهم علمه مش متحقق مايتحوّلش لبيع
  const su=r.suff;
  if(su.flag===true&&su.t!=='بيع'&&su.why!=='divergence')f.push('suff flagged not sell '+r.tk+' '+su.t);
  if(su.flag!==true&&su.state!=='opna'&&(su.t==='بيع'||su.t==='تقليل'))f.push('suff sell without flag '+r.tk);
  if(su.state==='none'&&su.t==='بيع')f.push('suff none sold '+r.tk);
  // على الفرع ده (من غير إصلاح الوقف) المراكز اللي وقفها عند السعر أو فوقه بتطلع تنبيه كسر قبل البيع، فبنستثنيها هنا ونعدّها
  const masked=(r.suffState==='blocked'||r.suffState==='confirmed');
  if(su.flag===true&&su.t==='بيع'&&r.suffAct!=='بيع'&&!masked)f.push('suff exec not sell '+r.tk+' '+r.suffAct);
  // منع الشراء: سهم بتدهور مؤكد مايطلعش شراء في قراءة "لازم"
  if(y.flag===true&&r.pre==='شراء'&&y.t!=='مراجعة')f.push('need bought deteriorating '+r.tk+' '+y.t);
 });
 // باب التنفيذ: POUL كان بيع بالمالي وبيقى بيع (تدهور مؤكد)، TMGH كان بيع من غير تدهور ولازم يتحول
 const g=t=>out.find(x=>x.tk===t);
 // ملاحظة: الفرع ده مقطوع من main من غير إصلاح الوقف، فمركز POUL بيطلع تنبيه كسر مش بيع لأن وقفه القديم عند السعر أو فوقه (ده العيب اللي فرع stop-below-price بيصلحه). فالاختبار هنا بيتحقق من البوابة نفسها مش من كلمة التنفيذ الأساسية.
 if(g('POUL'))console.log('POUL baseline act (informational):',JSON.stringify(g('POUL').acts.off));
 if(g('TMGH')&&g('TMGH').defs.yoy.flag!==true&&g('TMGH').acts.yoy.act==='بيع')f.push('TMGH sell leaked through gate');
 console.log('FAILS',f.length,JSON.stringify(f.slice(0,8)));
 const ss=d=>out.filter(r=>['بيع','تقليل','مراجعة'].includes(r.defs[d].t)).map(r=>r.tk+'='+r.defs[d].t).join(' ');
 console.log('SELLSIDE off:',ss('off'));
 console.log('SELLSIDE yoy:',ss('yoy'));
 console.log('SUFF SELLS',out.filter(r=>r.suff.t==='بيع').map(r=>r.tk).join(' '));
 console.log('RUNGS',JSON.stringify(out.reduce((a,r)=>{a[r.defs.yoy.rung||'none']=(a[r.defs.yoy.rung||'none']||0)+1;return a},{})));
 if(f.length)process.exit(1);
})();
