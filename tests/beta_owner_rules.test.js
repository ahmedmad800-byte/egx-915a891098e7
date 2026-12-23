const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const ROOT=path.join(__dirname,'..');
function el(){const e={style:{},dataset:{},classList:{add(){},remove(){},toggle(){},contains(){return false}},children:[],innerHTML:'',textContent:'',value:'',hidden:false,appendChild(x){this.children.push(x);return x},insertAdjacentHTML(){},addEventListener(){},removeEventListener(){},querySelector(){return el()},querySelectorAll(){return[]},closest(){return null},setAttribute(k,v){this[k]=v},getAttribute(k){return this[k]||null},remove(){},focus(){},click(){},scrollIntoView(){},getBoundingClientRect(){return{width:390,height:700,top:0,left:0}}};return e}
const app=el(),body=el();body.innerText='x'.repeat(500);const store=new Map();
if(process.env.STATE)store.set('egx_real_v1',fs.readFileSync(process.env.STATE,'utf8'));
const sandbox={console,URL,Blob:class{},setTimeout:()=>0,clearTimeout(){},setInterval:()=>0,clearInterval(){},requestAnimationFrame:fn=>fn&&fn(),alert(){},confirm(){return true},prompt(){return null},navigator:{},location:{search:'?nosync=1',hash:'#/home',pathname:'/index.html',origin:'http://localhost',protocol:'http:',replace(){},reload(){}},localStorage:{getItem:k=>store.has(k)?store.get(k):null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)},sessionStorage:{getItem:()=>null,setItem(){},removeItem(){}},document:{body,documentElement:el(),querySelector:s=>s==='#app'?app:el(),querySelectorAll:()=>[],getElementById:()=>el(),createElement:()=>el(),addEventListener(){},visibilityState:'visible'},fetch:async u=>{const f=path.join(ROOT,String(u).split('?')[0]);try{const txt=fs.readFileSync(f,'utf8');return{ok:true,status:200,json:async()=>JSON.parse(txt),text:async()=>txt}}catch(e){return{ok:false,status:404,json:async()=>({}),text:async()=>''}}}};
sandbox.window=sandbox;sandbox.globalThis=sandbox;sandbox.addEventListener=()=>{};sandbox.removeEventListener=()=>{};sandbox.scrollTo=()=>{};sandbox.innerWidth=390;sandbox.innerHeight=844;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(ROOT,'data.js'),'utf8'),sandbox);
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let main=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).pop();
main+=`;globalThis.__api={get S(){return S},set S(v){S=v},RAW,META,ST,CF,getRC,calcAll,decSix,capCalc,stockCapPct,sizeChain,totals,wBase,perfDefs,cashGate,sectorState,Stocks,Portfolio,Analysis,Home:typeof _Home!=='undefined'?_Home:null,cmpCardPair,fairCard3,fvSuspended,FV131,sectorPEInfo,entryConds,reinfConds,applyInp,syncST,APPVER};`;
vm.runInContext(main,sandbox);
(async()=>{for(let i=0;i<25;i++){await Promise.resolve();await new Promise(r=>setTimeout(r,10));}
 const A=sandbox.__api;A.applyInp();A.syncST();let rc=A.getRC();
 assert.strictEqual(A.APPVER,'beta-2026-12-22.2-fv131');
 assert.strictEqual(A.capCalc('ADIB').cap,25);assert.strictEqual(A.capCalc('JUFO').cap,23);
 assert.strictEqual(A.capCalc('MFPC').cap,20);assert.strictEqual(A.capCalc('POUL').cap,15);
 assert.strictEqual(A.capCalc('LCSW').cap,15);assert.strictEqual(A.capCalc('VLMRA').cap,15);
 assert.strictEqual(A.capCalc('CLHO').cap,15);assert.strictEqual(A.capCalc('ISPH').cap,17);
 assert.strictEqual(A.capCalc('RMDA').cap,19);assert.strictEqual(A.capCalc('ORAS').cap,null);
 for(const r of A.RAW){const c=A.capCalc(r[0]).cap;assert(c===null||(c>=15&&c<=25),r[0]+' cap '+c);assert.notStrictEqual(c,35)}
 // Sector: alert at 35, room to 40; block at 40.
 let sc=A.sizeChain(10000,{cap:.25,pos:0,secVal:3500,cashFree:10000});
 assert(sc.secAlert&&!sc.secBlock&&sc.secRoom===500);
 sc=A.sizeChain(10000,{cap:.25,pos:0,secVal:4000,cashFree:10000});
 assert(sc.secAlert&&sc.secBlock&&sc.secRoom===0);
 // Strong nearby resistance uses existing entrySmall factor.
 const noRes=A.sizeChain(10000,{cap:.25,pos:0,secVal:0,cashFree:10000});
 const res=A.sizeChain(10000,{cap:.25,pos:0,secVal:0,cashFree:10000,resNear:true});
 assert(Math.abs(res.cw-noRes.cw*.5)<1e-9);
 // No buy with a pending/failed hard gate.
 for(const r of A.RAW){const x=rc[r[0]];if(x.dec==='شراء')for(const i of [2,7,8,9,10,11,12])assert.strictEqual(x.g[i],1,r[0]+' gate '+i)}
 // Fair-value spread warning only: same manual approved value, extreme external spread.
 const before={dec:rc.ORWE.dec,size:rc.ORWE.size.cw,cap:A.capCalc('ORWE').cap,L:rc.ORWE.val.displayValue,Jr:rc.ORWE.Jr};
 A.S.inp=A.S.inp||{};A.S.inp.ORWE=Object.assign({},A.S.inp.ORWE,{fvman:before.L});A.CF.ext.ORWE=[before.L*3,null];A.applyInp();rc=A.calcAll();A.syncST();
 assert(rc.ORWE.fvWarn);assert.strictEqual(rc.ORWE.dec,before.dec);assert.strictEqual(rc.ORWE.size.cw,before.size);
 assert.strictEqual(A.capCalc('ORWE').cap,before.cap);assert.strictEqual(rc.ORWE.val.approved,null);assert(Math.abs(rc.ORWE.val.displayValue-before.L)<1e-9);assert(Math.abs(rc.ORWE.Jr-before.Jr)<1e-9);
 assert(A.fairCard3('ORWE').includes('القيم العادلة متباعدة وغير موثوقة'));
 // Suspended outputs.
 assert.strictEqual(rc.ORAS.size.cw,0);assert.strictEqual(rc.ORAS.target,null);assert.strictEqual(rc.ORAS.stop,null);
 assert(!A.Analysis('ORAS','overview').includes('محتاج كاش'));
 assert(A.fvSuspended('MFPC'));assert(!A.fairCard3('MFPC').includes('49.07'));
 // Screens.
 const watch=A.Stocks('','watch','tot');assert(watch.includes('المراقبة'));
 const cmp=A.Stocks('','cmp','tot');assert(cmp.includes('ADIB')&&cmp.includes('JUFO'));
 assert(A.Stocks('','all','tot').includes(A.APPVER));
 assert(A.Portfolio('overview').includes('داخل إجمالي المحفظة'));
 const pd=A.perfDefs();assert(pd.ok===false||(isFinite(pd.fullTwr)&&isFinite(pd.passiveCloud)));

 // v1.4.3: no approved value without complete qualified external source; refs/analysts separated.
 for(const r of A.RAW){const v=rc[r[0]].val;assert.strictEqual(v.approved,null,r[0]+' approved');assert.strictEqual(rc[r[0]].g[4],1,r[0]+' fv gate')}
 assert.strictEqual(JSON.stringify(rc.AMOC.val.refs),'[15.14]');
 assert.strictEqual(rc.FAIT.val.analyst[0].value,23.7);assert(!rc.FAIT.val.refs.includes(23.7));
 for(const t of ['ADIB','SAUD','FAIT']){assert.strictEqual(rc[t].val.fvState,'حسابي فقط/غير مكتمل');assert.strictEqual(rc[t].val.displayValue,null)}
 assert(A.fairCard3('FAIT').includes('نقص جودة الأصول'));assert(A.fairCard3('FAIT').includes('أهداف محللين (عمود منفصل)'));
 assert(A.fairCard3('JUFO').includes(A.FV131.honesty));assert(A.fairCard3('JUFO').includes('تقدير داخلي'));
 const pi=A.sectorPEInfo('أغذية');assert.strictEqual(pi.primary,22.2);assert.strictEqual(pi.reference,13.65);assert.strictEqual(pi.date,'2026-10-31');
 const ec=A.entryConds('BONY');const vr=ec.conds.find(c=>c.k==='valrev');assert(vr&&vr.shadow&&vr.state!=='failed');
 assert.strictEqual(rc.BONY.g[4],1);assert(!String(rc.BONY.FO).includes('مراجعة تقييم قبل الشراء'));
 assert.strictEqual(rc.ORAS.val.displayValue,null);assert.strictEqual(JSON.stringify(rc.ORAS.val.refs),'[]');
 console.log('beta_owner_rules: PASS');
})().catch(e=>{console.error(e.stack);process.exit(1)});
