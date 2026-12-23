/* sale_consistency.js — E13 (14 ديسمبر 2026): البيع المسجّل لازم يطابق المتبقي في الدفعات.
   العيب اللي كان: بيع 40 من 100 كان بيسيب المركز 100 (المتبقي rem مااتغيّرش)، والتطبيق كان
   بيكمل يحسب قرار على رقم غلط من غير ما يقول حاجة.
   المطلوب: تحذير ظاهر + حجب القرار للسهم ده + منع تسجيل بيع جديد عليه.
   تشغيل: node tests/sale_consistency.js   (ROOT=... لتشغيله على نسخة تانية)
   ملاحظة: الملف ده بيفشل على الكود قبل الإصلاح — ده المقصود. */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9741);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'text/javascript','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1');await sleep(12000);
 const out=await p.evaluate(()=>{
  const o={};
  const tk='POUL',pr=px(tk);
  S.cash=[{type:'إيداع',date:'2026-11-01',amt:100000}];S.revlog=[];
  /* الحالة اللي فيها العيب: اشتريت 100، اتباع 40، والمتبقي المسجل لسه 100 */
  S.lots=[{id:1,tk:tk,date:'2026-11-02',qty:100,rem:100,price:pr*0.9,fee:0}];
  S.sells=[{tk:tk,date:'2026-12-09',qty:40,price:pr,net:40*pr,pl:0}];RCdirty++;
  o.hasFn=(typeof saleMismatch==='function')&&(typeof saleWarn==='function')&&(typeof saleMismatches==='function');
  o.mm=o.hasFn?saleMismatch(tk):null;
  try{saleWarn()}catch(e){o.warnErr=String(e)}
  const bw=document.getElementById('salewarn');
  o.warnShown=!!bw;o.warnText=bw?bw.textContent.replace(/\s+/g,' ').slice(0,200):'';
  const g=sellGateApply(tk,'بيع');
  o.gate={v:g&&g.v,why:g&&g.why,state:g&&g.gate&&g.gate.state};
  const e1=execAction(tk);
  o.exec={act:e1&&e1.act,cls:e1&&e1.cls};
  o.posQ=(position(tk)||{}).q;
  /* الحالة السليمة: نفس البيع بس المتبقي اتخفض (100 − 40 = 60) ⇒ مفيش تحذير ولا حجب */
  S.lots=[{id:2,tk:tk,date:'2026-11-02',qty:100,rem:60,price:pr*0.9,fee:0}];RCdirty++;
  o.mm2=o.hasFn?saleMismatch(tk):'noFn';
  try{saleWarn()}catch(e){}
  o.warnShown2=!!document.getElementById('salewarn');
  o.posQ2=(position(tk)||{}).q;
  /* محفظة من غير أي بيع: ممنوع أي تحذير كاذب */
  S.lots=[];S.sells=[];
  RAW.map(r=>r[0]).slice(0,12).forEach((t,i)=>S.lots.push({id:10+i,tk:t,date:'2026-11-02',qty:10,rem:10,price:px(t)*0.9,fee:0}));
  RCdirty++;
  o.falsePos=o.hasFn?saleMismatches().length:null;
  try{saleWarn()}catch(e){}
  o.warnShown3=!!document.getElementById('salewarn');
  /* دفعة ناقصة qty (زي fixtures الاختبارات القديمة): مش بنقدر نطابق ⇒ ممنوع تحذير كاذب */
  S.lots=[{tk:'ADIB',rem:100,date:'2026-11-02',price:px('ADIB')*0.9,fee:0}];S.sells=[];RCdirty++;
  o.mm3=o.hasFn?saleMismatch('ADIB'):'noFn';
  return o;
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('saleMismatch/saleWarn موجودين',out.hasFn===true,out.hasFn);
 ok('الفرق اتكشف (اشتريت 100 · اتباع 40 · متبقي 100)',!!out.mm&&out.mm.bought===100&&out.mm.sold===40&&out.mm.rem===100&&out.mm.gap===-40,out.mm);
 ok('تحذير ظاهر على الشاشة',out.warnShown===true,out.warnShown);
 ok('التحذير بيسمّي السهم',/POUL/.test(out.warnText||''),out.warnText);
 ok('بوابة البيع بتحجب القرار',out.gate&&out.gate.v==='مراجعة',out.gate);
 ok('سبب الحجب مكتوب',out.gate&&out.gate.why==='salemismatch',out.gate);
 ok('باب التنفيذ بيعرض مراجعة',!!out.exec&&/مراجعة/.test(out.exec.act||''),out.exec);
 ok('المركز نفسه مااتغيّرش بالتصحيح التلقائي (لسه 100)',out.posQ===100,out.posQ);
 ok('بيع جزئي مطابق (100 − 40 = 60) مفيش تحذير',out.mm2===null,out.mm2);
 ok('التحذير بيتشال لما الأرقام تتطابق',out.warnShown2===false,out.warnShown2);
 ok('المركز في الحالة المطابقة 60',out.posQ2===60,out.posQ2);
 ok('محفظة من غير بيع: صفر تحذير كاذب',out.falsePos===0,out.falsePos);
 ok('مفيش تحذير في محفظة سليمة',out.warnShown3===false,out.warnShown3);
 ok('دفعة ناقصة البيانات بتتخطى مش بتتحسب عيب',out.mm3===null,out.mm3);
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify(out.gate)+' '+JSON.stringify(out.exec));
 process.exit(fails?1:0);
})();
