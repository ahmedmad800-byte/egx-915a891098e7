/* sync.js — بعد إزالة السحب السحابي (23 ديسمبر 2026): مفيش طلب شبكة للحالة، والتطبيق بيقول متوقفة.
   Run from the repo root: node tests/sync.js */
const path=require('path'),fs=require('fs'),http=require('http');
const puppeteer=require(process.env.PUPPETEER_CORE||'/tmp/node_modules/puppeteer-core');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..'),PORT=+(process.env.PORT||9199);
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;const v=g===undefined?'':(typeof g==='object'?JSON.stringify(g):String(g));console.log('FAIL  '+n+'   got: '+v.slice(0,400))}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function serve(dir,port){return new Promise(r=>{const s=http.createServer((q,res)=>{const u=decodeURIComponent(q.url.split('?')[0]);
 let f=path.join(dir,u);if(f.endsWith('/'))f+='index.html';fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);res.end('');return}res.writeHead(200,{'content-type':f.endsWith('.html')?'text/html;charset=utf-8':f.endsWith('.json')?'application/json':'text/javascript'});res.end(d)})}).listen(port,()=>r(s))})}
(async()=>{
 const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--disable-dev-shm-usage']});
 const sv=await serve(ROOT,PORT);const p=await b.newPage();
 const ERR=[];p.on('pageerror',e=>ERR.push(String(e).slice(0,200)));
 await p.evaluateOnNewDocument(()=>{window.__FETCHES=[];const of=window.fetch;window.fetch=function(u,o){try{window.__FETCHES.push(String(u))}catch(e){};return of.apply(this,arguments)}});
 await p.goto('http://localhost:'+PORT+'/index.html?n=1',{waitUntil:'domcontentloaded'});
 for(let i=0;i<80;i++){await sleep(200);if(await p.evaluate(()=>!!window.DGATE_OK))break}
 await sleep(1200);
 const st=async()=>p.evaluate(()=>({last:SYNC_LAST,fetches:(window.__FETCHES||[]).filter(u=>/portfolio\.json/.test(u)),
   card:(More('settings')||'').indexOf('مزامنة المحفظة')>=0,
   stopped:(More('settings')||'').indexOf('متوقفة')>=0,
   backup:(More('settings')||'').indexOf('نسخة احتياطية JSON')>=0,
   noindex:!!document.querySelector('meta[name="robots"]')&&/noindex/.test(document.querySelector('meta[name="robots"]').content),
   restore:typeof syncRestore==='function'}));
 let s=await st();
 ok('1 مفيش طلب شبكة لملف الحالة',s.fetches.length===0,s.fetches);
 ok('2 المزامنة بترجع off',s.last&&s.last.status==='off'&&s.last.why==='nopublish',s.last);
 const r=await p.evaluate(()=>syncPull());
 ok('3 نداء مباشر لـsyncPull برضه off من غير شبكة',r&&r.status==='off',r);
 s=await st();
 ok('4 مفيش طلب شبكة بعد النداء المباشر',s.fetches.length===0,s.fetches);
 ok('5 كارت المزامنة موجود وبيقول متوقفة',s.card&&s.stopped,{card:s.card,stopped:s.stopped});
 ok('6 التصدير/الاستيراد موجود',s.backup===true);
 ok('7 <meta robots=noindex> موجود',s.noindex===true);
 ok('8 الاسترجاع المحلي موجود',s.restore===true);
 ok('9 مفيش أخطاء صفحة',ERR.length===0,ERR.slice(0,2));
 console.log('----- '+pass+' ناجح، '+fails+' فاشل');
 await b.close();sv.close();
})().catch(e=>{console.error('ERR',e);process.exit(1)});
