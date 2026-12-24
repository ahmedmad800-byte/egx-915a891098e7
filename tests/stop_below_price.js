/* stop_below_price.js — rewritten 24/12 for the ladder rule (the previous version encoded the supportStop rule).
   The ladder governs the stop: strongest rank by bounce count below the price, ties to the nearer; where no rank
   exists below the price, the fifth tier — the lowest close of the last 126 sessions.
   What this replay asserts, over the 974 historical entry prices in the fixture:
     1  no entry can produce a stop at or above its price (null is allowed: "no stop" is honest, a stop above the price is not)
     2  every stop is a ladder rank below the price, or the 126-session low (fifth tier)
     3  the fifth tier is used only when the ladder has no rank below the price
     4  no page error, and the 974 records are all accounted for
   Note: the ladder is built from the app's technical series, so this replay varies the entry price, not the series.
   Run: node tests/stop_below_price.js */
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
   if(idx<0){out.push({tk,d,entry,err:'no bar for '+d});return}
   S.hist[tk]=full.slice(0,idx+1);S.prices[tk]=entry;
   let stop=null,txt='',err=null,ranks=[],lo126=null;
   try{
    const c=stopCalc(tk);stop=c.v;txt=c.txt;
    const ser=(ST[tk]&&ST[tk].tc&&ST[tk].tc.ser)||null;
    if(ser){const lad=ladder(ser,entry);ranks=((lad&&lad.S)||[]).filter(x=>isN(x.lv)&&x.lv<entry).map(x=>x.lv)}
    const hh=(S.hist[tk]||[]).filter(x=>isN(x.c)).slice(-126);let lo=null;hh.forEach(x=>{if(lo==null||x.c<lo.c)lo=x});lo126=lo?lo.c:null;
   }catch(e){err=String(e).slice(0,140)}
   out.push({tk,d,entry,stopOld,grid,stop,txt,err,hasRank:ranks.length>0,isRank:stop!=null&&ranks.some(function(x){return Math.abs(x-stop)<1e-9}),lo126,isLow:stop!=null&&lo126!=null&&Math.abs(stop-lo126)<1e-9});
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
 const foreign=res.filter(r=>r.stop!=null&&!r.isRank&&!r.isLow);
 ok('every stop is a ladder rank below the price or the 126-session low',foreign.length===0,foreign.slice(0,3));
 const t5=res.filter(r=>r.isLow&&r.hasRank);
 ok('the fifth tier is used only when the ladder has no rank below the price',t5.length===0,t5.slice(0,3));
 const fromRank=res.filter(r=>r.isRank).length,fromLow=res.filter(r=>r.isLow&&!r.isRank).length;
 const noStop=res.filter(r=>r.stop==null);
 const wronglyEmpty=noStop.filter(r=>r.lo126!=null&&r.lo126<r.entry);
 ok('no stop only when nothing sits below the price',wronglyEmpty.length===0,wronglyEmpty.slice(0,3));
 const noStopN=noStop.length;
 console.log('\nentries 974 | from a ladder rank: '+fromRank+' | from the fifth tier: '+fromLow+' | no stop (nothing below the price): '+noStopN);
 console.log(pass+' passed, '+fails+' failed');
 process.exit(fails?1:0);
})();
