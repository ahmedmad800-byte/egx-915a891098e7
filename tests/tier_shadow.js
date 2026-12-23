/* tier_shadow.js — S3 (14 ديسمبر 2026): تدرج السقف حسب الجودة، **ظل فقط**.
   أهم تأكيد: إضافة الطبقة ماغيّرتش أي قرار ولا وزن ولا سعة (diff = صفر)،
   والسقف الظل مابيفتحش شراء ولا بيغيّر stockCapPct/stockCapDef.
   تشغيل: node tests/tier_shadow.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9748);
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
  const tks=RAW.map(r=>r[0]);
  /* محفظة ثابتة عشان الوزن والسعة يبقوا أرقام حقيقية */
  S.lots=S.lots||[];S.lots.length=0;(S.cash||[]).length=0;S.sells=[];let id=1;
  tks.slice(0,6).forEach(t=>{const q=20;S.lots.push({id:id++,tk:t,date:'2026-11-02',qty:q,rem:q,price:px(t)*0.95,fee:0})});
  S.cash.push({type:'إيداع',date:'2026-11-01',amt:50000});RCdirty++;RC=null;RCkey='';
  const snap=()=>{const T=totals(),base=wBase(T),R=getRC();
   const rows={};tks.forEach(t=>{const q=position(t),x=R[t]||{};
    rows[t]={dec:x.dec||null,vw:(typeof verdictWord==='function'&&(verdictWord(t)||{}).t)||null,
      mv:q?+q.mv.toFixed(4):null,w:q&&base>0?+(q.mv/base*100).toFixed(6):null,
      cap:stockCapPct(t),capDef:stockCapDef(t),has:hasStockCap(t)}});
   let alloc=null;try{alloc=JSON.stringify(allocTargets())}catch(e){alloc='ERR'}
   return {rows:rows,alloc:alloc,base:+base.toFixed(4)};
  };
  const before=snap();
  const tiers={};tks.forEach(t=>{tiers[t]=tierCap(t)});
  const after=snap();
  /* سهم سقفه الظل أعلى من سقفه الحالي/مالوش سقف */
  const higher=tks.filter(t=>{const ti=tiers[t];const cur=stockCapDef(t);return cur==null?ti.cap>0:ti.cap>Math.round(cur*100)});
  /* السقف الظل ممنوع يدخل أي حساب: stockCapPct لازم يفضل مبني على stockCapDef أو الافتراضي */
  const capCheck=tks.map(t=>{const d=stockCapDef(t);return {t:t,ok:d!=null?stockCapPct(t)===Math.round(d*100):stockCapPct(t)===Math.round((cfg().capStock||30))}});
  /* سهم بسقف ظل أعلى وسعره بعيد عن الدعم: القرار ممنوع يبقى شراء */
  const farBuy=tks.filter(t=>higher.indexOf(t)>=0).map(t=>{let e=null;try{e=execAction(t)}catch(_){}return {t:t,act:e&&e.act,dec:(getRC()[t]||{}).dec}}).filter(x=>x.act&&x.act==='شراء');
  return {before:before,after:after,tiers:tiers,higher:higher,capCheck:capCheck,farBuy:farBuy,txt:(typeof tierCapTxt==='function')?tierCapTxt(tks[0]):null};
 });
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const diff=[];
 Object.keys(o.before.rows).forEach(t=>{const a=o.before.rows[t],b=o.after.rows[t];
   if(JSON.stringify(a)!==JSON.stringify(b))diff.push({t:t,before:a,after:b})});
 ok('قرار ووزن وسعة الـ32 متطابقين قبل/بعد الطبقة',diff.length===0,diff.slice(0,3));
 ok('allocTargets متطابق',o.before.alloc===o.after.alloc,{b:o.before.alloc&&o.before.alloc.slice(0,80),a:o.after.alloc&&o.after.alloc.slice(0,80)});
 const cnt={1:0,2:0,3:0};Object.values(o.tiers).forEach(t=>cnt[t.level]++);
 ok('التدرج بيرجّع مستويات 1/2/3 لكل الـ32',Object.keys(o.tiers).length===32&&(cnt[1]+cnt[2]+cnt[3])===32,cnt);
 ok('السقوف من {15,25,35} بس',Object.values(o.tiers).every(t=>[15,25,35].includes(t.cap)),Object.values(o.tiers).map(t=>t.cap));
 const noTrend=Object.entries(o.tiers).filter(([k,v])=>(v.missing||[]).some(m=>/اتجاه الأرباح/.test(m)));
 ok('الأسهم بلا اتجاه أرباح بتتعلم «اتجاه الأرباح غير متاح»',noTrend.length>=1,noTrend.map(x=>x[0]));
 ok('كل سهم ليه سبب مكتوب',Object.values(o.tiers).every(t=>t.why&&t.why.length>5));
 ok('فيه أسهم سقفها الظل أعلى من الحالي (السقف الظل مش بيمنع)',o.higher.length>=1,o.higher);
 ok('نص العرض فيه «غير مفعّل»',/غير مفعّل/.test(String(o.txt)),o.txt);
 ok('السقف الظل مش داخل في stockCapPct',o.capCheck.every(x=>x.ok),o.capCheck.filter(x=>!x.ok).slice(0,4));
 ok('سهم بسقف ظل أعلى مابيدخلش شراء من السقف',o.farBuy.length===0,o.farBuy);
 console.log(pass+' passed, '+fails+' failed');
 console.log('FAILS '+fails+' '+JSON.stringify({cnt:cnt,higher:o.higher.slice(0,8),diff:diff.length}));
 process.exit(fails?1:0);
})();
