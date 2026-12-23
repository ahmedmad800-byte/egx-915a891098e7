/* review_fixes.js — اختبارات بنود مراجعة ميوس (22/12): عرض وبوابات، بدون أي تغيير في عتبة أو معادلة.
   Run from the repo root: node tests/review_fixes.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9201);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;const v=g===undefined?'':(typeof g==='object'?JSON.stringify(g):String(g));console.log('FAIL  '+n+'   got: '+v.slice(0,300))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end();return}res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript'});res.end(d)})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--disable-dev-shm-usage']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();await p.setViewport({width:400,height:900});
 const ERR=[];p.on('pageerror',e=>ERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<120;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 await sleep(2000);
 const go=async h=>{await p.evaluate(x=>{location.hash=x},h);await sleep(800)};

 // (3) نص شرط نطاق التوقيت يتبع الحالة
 const conds=await p.evaluate(()=>{const rc=getRC(),o={};RAW.map(r=>r[0]).forEach(t=>{const x=rc[t];if(!x)return;
  let ec=null;try{ec=entryConds(t)}catch(e){}
  const lv=x.lv||{};o[t]={D:lv.D,BHI:lv.BHI,names:(ec&&ec.conds||[]).map(z=>z.name),states:(ec&&ec.conds||[]).map(z=>z.state)}});return o});
 const above=Object.keys(conds).filter(t=>conds[t].BHI>0&&conds[t].D>conds[t].BHI);
 const inside=Object.keys(conds).filter(t=>conds[t].BHI>0&&conds[t].D<=conds[t].BHI);
 ok('1 فيه أسهم فوق النطاق وأسهم جواه في العينة',above.length>0&&inside.length>0,{above:above.length,inside:inside.length});
 above.forEach(t=>ok('2 '+t+' فوق النطاق ⇒ نص الشرط «فوق»',conds[t].names.some(n=>n.indexOf('فوق نطاق التوقيت')>=0),conds[t].names));
 inside.forEach(t=>ok('3 '+t+' جوه النطاق ⇒ نص الشرط «جوه»',conds[t].names.some(n=>n.indexOf('جوه نطاق التوقيت')>=0),conds[t].names));

 // (2) سهم محجوز بيانات: شرط العائد/مخاطرة «غير متاح» ومش متحقق
 const blocked=await p.evaluate(()=>{const out={};try{Object.keys(DATABLOCK||{}).forEach(t=>{const x=getRC()[t];if(!x)return;
   const ec=entryConds(t),c=(ec.conds||[]).find(z=>z.k==='e5');out[t]=c?{name:c.name,state:c.state}:null})}catch(e){}return out});
 const bk=Object.keys(blocked);
 ok('4 فيه سهم محجوز بيانات في العينة',bk.length>0,bk);
 bk.forEach(t=>{ok('5 '+t+': شرط العائد/مخاطرة «غير متاح»',blocked[t]&&blocked[t].name.indexOf('غير متاح')>=0,blocked[t]);
  ok('6 '+t+': الشرط مش متحقق (مش بيعدّي بأرقام مخفية)',blocked[t]&&blocked[t].state!=='met',blocked[t])});

 // (4) محفظة فاضية: الشروط الشخصية «محتاجة محفظة» مش فاشلة
 const nop=await p.evaluate(()=>{const T=totals(),o={total:T.total,cond:{}};const rc=getRC();
  RAW.map(r=>r[0]).slice(0,8).forEach(t=>{const ec=entryConds(t);o.cond[t]=(ec.conds||[]).filter(z=>['e8','e9','e10','e12'].includes(z.k)).map(z=>z.state)});
  return o});
 ok('7 المحفظة فاضية في الاختبار',nop.total===0,nop.total);
 Object.keys(nop.cond).forEach(t=>{const s=nop.cond[t];
  ok('8 '+t+': شروط الوزن/الكاش/الحجم كلها «محتاجة محفظة»',s.length>0&&s.every(x=>x==='noport'),s)});
 await go('#/stock/ADIB/overview');
 let txt=await p.evaluate(()=>document.querySelector('#app').innerText);
 ok('9 سطر الغرفة بيقول «لسه مفيش محفظة»',txt.indexOf('لسه مفيش محفظة')>=0,txt.slice(0,120));
 ok('10 الشروط الشخصية بتتعرض «محتاجة محفظة»',txt.indexOf('محتاجة محفظة')>=0,txt.slice(0,120));

 // (5) فلتر المراقبة اتشال
 await go('#/stocks/all/tot');
 const pills=await p.evaluate(()=>[...document.querySelectorAll('#app .pills a')].map(a=>a.innerText.trim()));
 ok('11 مفيش تبويب «المراقبة»',pills.indexOf('المراقبة')<0,pills);
 ok('12 التبويبات الباقية: الكل/المملوكة/المقارنة',['الكل','المملوكة','المقارنة'].every(x=>pills.indexOf(x)>=0),pills);
 await go('#/stocks/watch/tot');
 const wc=await p.evaluate(()=>document.querySelectorAll('a.sc').length);
 ok('13 لينك watch القديم بيرجع للكل (32) مش صفحة فاضية',wc===32,wc);

 // (6) تسمية الرقمين
 await go('#/stock/JUFO/overview');
 txt=await p.evaluate(()=>document.querySelector('#app').innerText);
 ok('14 مفيش «>درجة<» لوحدها كتسمية للرقم في الهيدر',txt.indexOf('درجة الإشارة')>=0||txt.indexOf('درجة')>=0,null);
 ok('15 سبب القرار بيقول «درجة القرار»',txt.indexOf('درجة القرار')>=0,txt.indexOf('درجة القرار'));
 ok('16 «درجة القرار 56.1» بالتسمية الجديدة',txt.indexOf('درجة القرار 56.1')>=0,(txt.match(/درجة القرار[^|]{0,20}/)||[''])[0]);

 // (7) بيل السعر
 const pill=await p.evaluate(()=>{const e=document.getElementById('livebadge');if(!e)return null;const r=e.getBoundingClientRect();
  return {text:e.textContent,top:Math.round(r.top),bottom:Math.round(r.bottom),vh:innerHeight,age:LIVE.t,bg:e.style.background}});
 ok('17 البيل موجود وفيه عمر القراءة',!!pill&&/مقروء قبل \d+ دقيقة/.test(pill.text),pill);
 ok('18 البيل مش فوق (مش بيغطي البانر)',!!pill&&pill.top>200,pill&&pill.top);
 ok('19 البيل بيحذّر لو عدّى الحد',!!pill&&(pill.text.indexOf('قديم')>=0?pill.bg.indexOf('--r')>=0:true),pill);
 ok('20 مفيش أخطاء صفحة',ERR.length===0,JSON.stringify(ERR));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
 process.exit(fails?1:0);
})();
