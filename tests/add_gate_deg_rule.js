/* add_gate_deg_rule.js — 24 ديسمبر 2026
   قرار ميوس: «deterioration flag alone does not close add gate; needs explicit gate rule».
   الاختبار بيتأكد إن البوابة بقت شرط مكتوب في reinfConds (k='deg') مربوط بفلاج التدهور،
   مش مستنتج من كلمة «مراجعة»، وإن السلوك زي ما هو: الفلاج شغال ⇒ التعزيز مقفول.
   تشغيل: node tests/add_gate_deg_rule.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9767);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
ok('1 the add gate has its own written condition', /push\('deg','فلاج التدهور يقفل التعزيز/.test(html));
ok('2 the condition reads the deterioration flag, not the decision word', /const _d=deterFlag\(tk\);dg=!!\(_d&&_d\.state==='ok'&&_d\.flag===true\)/.test(html));
ok('3 the release half is not invented', !/degRuleRelease|degRelease|reopenDeg/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const R=getRC(),rows=[];
  Object.keys(R).forEach(t=>{const x=R[t];if(!x||!x.lv)return;
   let d=null,rg=null;try{d=deterFlag(t)}catch(e){}
   try{rg=reinfConds(t)}catch(e){}
   const deg=(rg&&rg.conds)?rg.conds.filter(c=>c.k==='deg')[0]:null;
   rows.push({t:t,flag:!!(d&&d.state==='ok'&&d.flag),ok:rg?rg.ok:null,degState:deg?deg.state:null,degNote:deg?deg.note:null});});
  return rows;});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const flagged=o.filter(r=>r.flag), clean=o.filter(r=>!r.flag);
 ok('4 every stock with the flag has the deg condition failed', flagged.length>0&&flagged.every(r=>r.degState==='failed'), flagged.filter(r=>r.degState!=='failed').map(r=>r.t));
 ok('5 every stock without the flag has the deg condition met', clean.every(r=>r.degState==='met'), clean.filter(r=>r.degState!=='met').map(r=>r.t));
 ok('6 the flagged stocks still have the add gate closed', flagged.every(r=>r.ok===false), flagged.filter(r=>r.ok!==false).map(r=>r.t));
 ok('7 the condition names the rule in words', flagged.every(r=>/قاعدة مستقلة عن كلمة القرار/.test(String(r.degNote||''))), flagged.map(r=>r.degNote));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
