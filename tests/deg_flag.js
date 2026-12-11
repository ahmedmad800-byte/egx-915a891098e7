/* فلاج التدهور النسبي (11 ديسمبر 2026): أي فرع من أ/ب/ج على نفس الربع يفعّل.
   أ) الربح التشغيلي ≤ 50% من نفس الربع سنة فاتت، والهامش القديم ≥ 5%.
   ب) الهامش نزل ≥ 10 نقطة مئوية، والهامش القديم ≥ 10%.
   ج) تحوّل من موجب لسالب.
   الاختبار بيتحقق من الحالات المطلوبة ومن إن كل سهم فلاجه متحقق بيبقى معاه الربع و9M جنب بعض. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require('/tmp/node_modules/puppeteer-core');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(__dirname+'/..',9683);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:9683/index.html');await sleep(11000);
 const out=await p.evaluate(()=>{
  const tks=RAW.map(x=>x[0]),flags={};
  tks.forEach(tk=>{const d=deterFlag(tk);flags[tk]={state:d.state,flag:d.flag,rung:d.rung,a:d.a,b:d.b,c:d.c,note:d.note||''}});
  const c26=(window.CMP9M26&&window.CMP9M26.rows)||[],c25=(window.CMP9M&&window.CMP9M.rows)||[];
  /* صف AMOC 9M-2025 restated صف مقارنة موثّق في meta.extra_rows ومش من الـ32 — بيتستثنى من عدّ الناقص */
  const restated=c26.filter(r=>/restated/i.test(r.period_label||'')).map(r=>r.ticker);
  const nullOp=c26.filter(r=>!/restated/i.test(r.period_label||'')).filter(r=>!r.operating_profit||r.operating_profit.value==null).map(r=>r.ticker);
  const basis={};c26.forEach(r=>{const o=r.operating_profit||{};if(o.basis)basis[o.basis]=(basis[o.basis]||0)+1});
  const nitBad=c26.filter(r=>{const a=(r.net_income_attributable||{}).value,t=(r.net_income_total&&r.net_income_total.value!==undefined)?r.net_income_total.value:r.net_income_total;
    return t!=null&&a!=null&&Math.abs(a-t)<0.005}).map(r=>r.ticker);
  const poul25=c25.filter(r=>r.ticker==='POUL')[0];
  const synth={poul:degRule(16.2,0.2,664.6,9.31),small3:degRule(3,1.5,100,50),lcs:degRule(14.7,9.0,320.02,233.74),big:degRule(45.3,19.8,2384.13,1422.59),turn:degRule(5,2,10,-3)};
  return {n:tks.length,flags:flags,nullOp:nullOp,restated:restated,rows26:c26.length,basis:basis,nitBad:nitBad,poul25:(poul25.net_income_attributable||{}).value,synth:synth};
 });
 await b.close();sv.close();
 const f=[];
 if(errs.length)f.push('pageerror: '+errs[0]);
 const F=out.flags;
 // الحالات المطلوبة
 if(!(F.POUL&&F.POUL.flag===true&&F.POUL.a===true&&F.POUL.b===true))f.push('POUL must trigger a and b: '+JSON.stringify(F.POUL));
 if(!(F.LCSW&&F.LCSW.flag===false))f.push('LCSW must not flag: '+JSON.stringify(F.LCSW));
 if(!(F.OLFI&&F.OLFI.flag===false))f.push('OLFI must not flag: '+JSON.stringify(F.OLFI));
 // قاعدة الهامش 3% اللي اتنصّف: أ مش هتشتغل (الهامش القديم أقل من 5%) وب مش هتشتغل (أقل من 10%)
 if(out.synth.small3.flag!==false)f.push('3% margin halved must not flag: '+JSON.stringify(out.synth.small3));
 if(out.synth.turn.flag!==true||out.synth.turn.c!==true)f.push('turn to loss must flag via c');
 // كل فلاج متحقق لازم يشرح الربع و9M جنب بعض
 Object.keys(F).forEach(tk=>{const d=F[tk];if(d.state!=='ok')return;
  if(d.rung!=='Q')f.push('rung not Q '+tk);
  if(d.flag===true&&!(d.note.indexOf('الربع')>=0&&d.note.indexOf('9M')>=0))f.push('flag note misses quarter/9M '+tk);
  if(d.flag===true&&!(d.a||d.b||d.c))f.push('flag without branch '+tk);
 });
 // البيانات
 if(out.rows26!==33)f.push('cmp9m2026 rows != 33 (32 + the documented AMOC restated comparative row): '+out.rows26);
 if(out.restated.length!==1||out.restated[0]!=='AMOC')f.push('AMOC restated comparative row missing: '+JSON.stringify(out.restated));
 if(out.nullOp.length!==3)f.push('operating_profit still null on '+out.nullOp.length+': '+out.nullOp.join(','));
 if(JSON.stringify(out.nullOp.slice().sort())!==JSON.stringify(['MILS','ORWE','PHDC']))f.push('unexpected nulls '+out.nullOp.join(','));
 if(out.basis.printed_9m!==9||out.basis.canonical_qsum!==8||out.basis.feed_9m!==3)f.push('basis counts '+JSON.stringify(out.basis));
 if(out.nitBad.length)f.push('net_income_total still copies attributable: '+out.nitBad.join(','));
 if(Math.abs(out.poul25-2333.10)>0.005)f.push('POUL 2025 attributable not 2333.10: '+out.poul25);
 console.log('FLAGGED',Object.keys(F).filter(t=>F[t].flag===true).join(' '));
 console.log('BASIS',JSON.stringify(out.basis),'NULLOP',out.nullOp.join(','));
 console.log('CHANGED vs 9M rule: newly', ['MFPC','AMIA','ARCC'].map(t=>t+'='+F[t].flag).join(' '), '| dropped', ['LCSW','VLMRA','CLHO'].map(t=>t+'='+F[t].flag).join(' '));
 console.log('FAILS',f.length,JSON.stringify(f.slice(0,8)));
 if(f.length)process.exit(1);
})();
