/* targets_s2.js — S2 (14 ديسمبر 2026): الهدف من المقاومة الحقيقية، والبديل من تذبذب 6 شهور.
   القرار: مقاومة مسجلة = الهدف مهما بعُدت (اتشال شرط المدى المعقول)، ومفيش سهم بلا هدف.
   الهدف البديل معلَّم «مدى حركة متوقع من التذبذب» ومبيبقاش سبب خروج (مش بيحوّل القرار لتقليل).
   تشغيل: node tests/targets_s2.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9746);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const r={};
  const tk='POUL',pxv=px(tk),x=getRC()[tk]||{};
  r.hasVol=typeof vol6m==='function';
  r.vol=vol6m(tk);
  r.resTarget=tgtInfo(tk);
  /* كل الأسهم: مقاومة مسجلة ⇒ الهدف = المقاومة نفسها */
  r.allRes=RAW.map(q=>{const t=q[0],ti=tgtInfo(t),pl=(getRC()[t]||{}).plan||{};
    return {tk:t,kind:ti.kind,t:ti.t,res:isN(pl.res)?pl.res:null}});
  /* اختبار الفرعين بـstub على getRC: مقاومة تحت السعر، وبلا مقاومة خالص */
  const orig=getRC;
  const withRes=(v)=>{window.getRC=()=>{const R=orig(),c=Object.assign({},R);c[tk]=Object.assign({},R[tk]||{},{});c[tk].plan=Object.assign({},(R[tk]||{}).plan||{},{res:v});return c}};
  withRes(pxv*0.98);
  const vw1=verdictWord(tk);
  withRes(null);
  const ti2=tgtInfo(tk),vw2=verdictWord(tk);
  window.getRC=orig;
  return Object.assign(r,{vwAboveRes:vw1&&vw1.t,alt:ti2,vwAlt:vw2&&vw2.t,altT:ti2&&ti2.t,vwSrc:String(verdictWord).slice(0,400)});
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 ok('vol6m موجودة وبترجع رقم',o.hasVol===true&&typeof o.vol==='number'&&o.vol>0,o.vol);
 ok('POUL هدفه مقاومته المسجلة (مش 7.35)',o.resTarget&&o.resTarget.kind==='res'&&Math.abs(o.resTarget.t-8.343)<0.02,o.resTarget);
 ok('كل الـ32 هدفهم من مقاومة مسجلة (مفيش سهم بلا هدف)',o.allRes.every(z=>z.kind!=='na'),o.allRes.filter(z=>z.kind==='na').map(z=>z.tk));
 /* شرط «تقليل بسبب الهدف» مربوط بالمقاومة الحقيقية بس — بيتأكد من نص الدالة نفسها،
    لأن الحالة الحقيقية (السعر يعلى المقاومة بعد ما الهدف اتحدد) مش بتتحاكى بضربة واحدة. */
 ok('شرط التقليل مربوط بالمقاومة الحقيقية بس',/kind==='res'/.test(String(o.vwSrc||'')),String(o.vwSrc||'').slice(0,120));
 ok('سهم بلا مقاومة ⇒ هدف بديل من التذبذب',o.alt&&o.alt.kind==='vol'&&o.altT>0,o.alt);
 ok('البديل مكتوب عليه «مدى حركة متوقع من التذبذب»',o.alt&&/مدى حركة متوقع من التذبذب/.test(o.alt.basis),o.alt&&o.alt.basis);
 ok('البديل مبيبقاش سبب تقليل',o.vwAlt!=='تقليل',o.vwAlt);
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify({vol:o.vol,res:o.resTarget,alt:o.alt&&{kind:o.alt.kind,t:o.alt.t,basis:o.alt.basis},vwAlt:o.vwAlt}));
 process.exit(fails?1:0);
})();
