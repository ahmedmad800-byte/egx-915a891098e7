/* stop_below_price.js — permanent test for the "a stop must sit below the price" fix (branch stop-below-price).
   Run from the repo root:   node tests/stop_below_price.js
   Needs: node, chrome at /usr/bin/google-chrome, puppeteer-core at $PUPPETEER_CORE or /tmp/node_modules/puppeteer-core.
   What it does: replays 974 entry points (27 names, 02/01/2019 .. 26/11/2026, entries every 63 and every 126 sessions
   from bar 126) through the real stopCalc() in the real build, with the real 126-bar window ending at each entry.
   Fixture: tests/fixtures/stop_entries.json — the series (d,h,l,c) and, per entry, the price and the stop the pre-fix
   code returned there.
   Asserted:
     1  no entry can produce a stop at or above its price (null is allowed: "no stop" is honest, a stop above the price is not)
     2  every entry whose pre-fix stop was already below the price keeps exactly that stop — the fix is additive only
     3  every entry whose pre-fix stop was at or above the price changes, and the count of those is 130 of 974
     4  no page error, and the 974 records are all accounted for
   Nothing is saved: the app runs on a throwaway profile and the test never calls save(). */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9103);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{let f=path.join(dir,decodeURIComponent(q.url.split('?')[0]));if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end()}else{res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript'});res.end(d)}})}).listen(port,()=>r(s))})}
(async()=>{
 const F=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures','stop_entries.json'),'utf8'));
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const PAGEERR=[];p.on('pageerror',e=>PAGEERR.push(String(e).slice(0,200)));
 await p.goto('http://localhost:'+PORT+'/index.html?n=1&nosync=1');await sleep(8000);
 const res=await p.evaluate((F)=>{
  const bars={};
  Object.keys(F.series).forEach(tk=>{bars[tk]=F.series[tk].map(row=>{const a=row.split(',');return {d:a[0],o:null,h:+a[1],l:+a[2],c:+a[3],v:0}})});
  const out=[];
  F.entryRows.forEach(([tk,d,entry,stopOld,grid])=>{
   const full=bars[tk]||[];let idx=-1;for(let i=full.length-1;i>=0;i--){if(full[i].d===d){idx=i;break}}
   if(idx<0){out.push({tk,d,entry,stopOld,err:'no bar for '+d});return}
   S.hist[tk]=full.slice(0,idx+1);S.prices[tk]=entry;
   let stop=null,txt='',err=null,ssLevel=null;
   try{const c=stopCalc(tk);stop=c.v;txt=c.txt;ssLevel=(c.supp&&c.supp.level!=null)?c.supp.level:null}catch(e){err=String(e).slice(0,140)}
   out.push({tk,d,entry,stopOld,grid,stop,txt,ssLevel,err});
  });
  return out;
 },F);
 await b.close();sv.close();
 ok('no page errors',PAGEERR.length===0,PAGEERR);
 ok('974 records replayed',res.length===974,res.length);
 const errs=res.filter(r=>r.err);
 ok('every entry found its bar and ran stopCalc without throwing',errs.length===0,errs.slice(0,3));
 const bad=res.filter(r=>r.stop!=null&&!(r.stop<r.entry));
 ok('no entry has a stop at or above its price',bad.length===0,{count:bad.length,sample:bad.slice(0,3)});
 const wasBelow=res.filter(r=>r.stopOld!=null&&r.stopOld<r.entry);
 const wasBad=res.filter(r=>r.stopOld!=null&&r.stopOld>=r.entry);
 ok('130 of the 974 entries had a stop at or above the price before the fix',wasBad.length===130,wasBad.length);
 ok('the rest (844) were below the price',wasBelow.length===844,wasBelow.length);
 /* the fixture carries stops rounded to 4 decimals, so compare with a 0.001 tolerance */
 const changed=wasBelow.filter(r=>r.stop==null||Math.abs(r.stop-r.stopOld)>0.001);
 ok('the fix leaves every already-valid stop untouched (tolerance 0.001)',changed.length===0,{count:changed.length,sample:changed.slice(0,3)});
 const stillBad=wasBad.filter(r=>r.stop!=null&&!(r.stop<r.entry));
 ok('every defective entry is now a stop below the price or no stop at all',stillBad.length===0,stillBad.length);
 const refused=wasBad.filter(r=>r.stop==null);
 const lowered=wasBad.filter(r=>r.stop!=null);
 ok('defective entries split into lowered stops and refused stops',refused.length+lowered.length===130,{lowered:lowered.length,refused:refused.length});
 const ssBad=res.filter(r=>r.ssLevel!=null&&r.ssLevel>=r.entry);
 ok('where supportStop sat at or above the price, its level is never returned as the stop',ssBad.every(r=>r.stop!==r.ssLevel),ssBad.filter(r=>r.stop===r.ssLevel).slice(0,3));
 const txtOk=res.filter(r=>r.stop==null).every(r=>/مفيش دعم تحت السعر/.test(r.txt||''));
 ok('a refused stop says so in its text',txtOk,res.filter(r=>r.stop==null).slice(0,2).map(r=>r.txt));
 console.log('\nentries 974 (647 distinct dates across 27 names) | pre-fix stops at or above price: 130 | now lowered: '+lowered.length+' | now refused (no stop): '+refused.length);
 console.log('entries whose stop was already valid and unchanged: '+wasBelow.length);
 console.log(pass+' passed, '+fails+' failed');
 process.exit(fails?1:0);
})();
