/* bony_fv_margin.js — 24 ديسمبر 2026
   قرار 24/12: أرباح إعادة تقييم العقارات الاستثمارية بند منفصل ومش داخل هامش التشغيل،
   والفلاج لازم يتحسب على الأساسين — الربعين بدون الربح، مش ناحية واحدة (قرار ميوس).
   تشغيل: node tests/bony_fv_margin.js */
const fs=require('fs'),path=require('path'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9769);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
const data=JSON.parse(fs.readFileSync(path.join(ROOT,'p/7720a1c09b6aea13dc735626/quarterly_all.json'),'utf8'));
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':'application/json','cache-control':'no-store'});res.end(d)}})}).listen(port,()=>r(s))})}
const per=d=>data.BONY.periods.filter(p=>p.period_end===d)[0];
ok('1 the two BONY quarters carry the fair-value gain as its own field',
   per('2026-09-30').key_items.fv_gain.value===131.372861&&per('2025-09-30').key_items.fv_gain.value===950.870459,
   [per('2026-09-30').key_items.fv_gain,per('2025-09-30').key_items.fv_gain]);
ok('2 the rule is written in the code and applies to both sides', /const _fvBoth=\(isN\(last\.fv\)&&isN\(prev\.fv\)\)/.test(html)&&/const _opL=_fvBoth\?\(last\.op-last\.fv\):last\.op,_opP=_fvBoth\?\(prev\.op-prev\.fv\):prev\.op;/.test(html));
ok('3 the 9M line is marked as still including the gain', /9M \(شامل أرباح إعادة التقييم\)/.test(html));
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const errs=[];p.on('pageerror',e=>errs.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<100;i++){await sleep(250);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 const o=await p.evaluate(()=>{
  const out={};
  ['BONY','POUL','AMIA','ARCC','MFPC'].forEach(t=>{let d=null;try{d=deterFlag(t)}catch(e){}
   out[t]=d?{flag:!!d.flag,a:d.a,b:d.b,c:d.c,qaM:d.qaM,qbM:d.qbM,qg:d.qg,note:(d.note||'')}:null;});
  let vw=null;try{vw=verdictWord('BONY')}catch(e){}
  out._word=vw?{t:vw.t,why:vw.why}:null;
  return out;});
 await b.close();sv.close();
 if(errs.length){fails++;console.log('FAIL  pageerror '+errs[0])}
 const bony=o.BONY;
 ok('4 BONY margin without the gain: 56.95% -> 68.07%', Math.abs(bony.qbM-56.953947)<0.001&&Math.abs(bony.qaM-68.066671)<0.001, [bony.qbM,bony.qaM]);
 ok('5 BONY operating without the gain: 125 -> 186 million, up 49.06%', Math.abs(bony.qg-49.063336)<0.001, bony.qg);
 ok('6 no branch fires for BONY', bony.a===false&&bony.b===false&&bony.c===false&&bony.flag===false, [bony.a,bony.b,bony.c,bony.flag]);
 ok('7 the note says the gain was taken out on both sides', /بدون أرباح إعادة تقييم العقارات/.test(bony.note)&&/125 ← 186/.test(bony.note), bony.note.slice(0,220));
 ok('8 BONY word leaves «مراجعة»', o._word&&o._word.t==='انتظار'&&!o._word.why, o._word);
 ok('9 the other four keep their flags', ['POUL','AMIA','ARCC','MFPC'].every(t=>o[t]&&o[t].flag===true), ['POUL','AMIA','ARCC','MFPC'].map(t=>[t,o[t]&&o[t].flag]));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 if(fails)process.exit(1);
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
