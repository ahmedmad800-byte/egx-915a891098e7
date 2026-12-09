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
  const out={reinfWhileBroken:[],reinfWithTrim:[],flagOnDefect:[],flags:[],rrCells:[],levelMismatch:[],brokenNoNumbers:[],nearHide:[],wordSplit:[]};
  tks.forEach(tk=>{
    const g=reinfGate(tk),x=getRC()[tk]||{},f=addFund(tk),q=qRead(tk);
    if(g&&g.show&&f.state!=='met')out.reinfWhileBroken.push(tk);
    if(g&&g.show&&(x.dec==='تقليل'||x.dec==='بيع'))out.reinfWithTrim.push(tk);
    if(!q.na&&q.on&&(q.defect||q.defectLY))out.flagOnDefect.push(tk);
    if(!q.na&&q.on)out.flags.push(tk);
    const lv=x.lv||{},RS=rrShow(tk);
    if(!isN(lv.TS)&&RS.txt!=='—')out.rrCells.push(tk+'='+RS.txt);
    if(!RS.ok&&RS.why==='near')out.nearHide.push(tk);
    if(RS.ok&&!(RS.txt&&RS.txt.length))out.rrCells.push(tk+'=empty');
    if(RS.why==='near'&&RS.full.indexOf('نص ATR')<0)out.nearHide.push(tk+':full');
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
 ok('4 flags equal the rule output (MFPC,POUL on this data)',res.flags.slice().sort().join(',')==='MFPC,POUL',res.flags);
 ok('5 reward/risk cell is "—" when there is no stop',res.rrCells.length===0,res.rrCells);
 ok('6 review level equals the effective stop',res.levelMismatch.length===0,res.levelMismatch);
 ok('7 a broken financial condition states its numbers',res.brokenNoNumbers.length===0,res.brokenNoNumbers);
 ok('8 no page error',PAGEERR.length===0,PAGEERR.slice(0,2));
 ok('9 MFPC reward/risk is shown as "غير متاح" (stop nearer than half ATR)',res.nearHide.indexOf('MFPC')>=0,res.nearHide.filter(x=>x.indexOf(':')<0).length+' names hidden');
 ok('10 one decision word per stock (review word yields to the analytical decision)',res.wordSplit.length===0,res.wordSplit);
 console.log('\n'+pass+' passed, '+fails+' failed');
 process.exit(fails?1:0);
})();
