/* اختبار نظام التوزيع الشهري (مواصفة أحمد 11/12/2026 18:26) على بيانات التطبيق.
   قراءة فقط: data.js (أسعار خام + أحداث مؤسسية) + آخر 9 جلسات من prices.json
   + hist2019.json (خام) لحساب القوة النسبية قبل بداية نافذة التطبيق.
   مفيش أي تعديل على أي قاعدة حية في التطبيق. */
'use strict';
const fs=require('fs');
const path=require('path');
const ROOT=path.join(__dirname,'..');
const P=path.join(ROOT,'p','7720a1c09b6aea13dc735626');

/* ---------- تحميل البيانات ---------- */
const src=fs.readFileSync(path.join(ROOT,'data.js'),'utf8');
const {EGXD}=new Function(src+';return {EGXD,ANL,PAT,CND};')();
const prices=JSON.parse(fs.readFileSync(path.join(P,'prices.json'),'utf8'));
const h19=JSON.parse(fs.readFileSync(path.join(P,'hist2019.json'),'utf8'));
const CMS=JSON.parse(fs.readFileSync(path.join(P,'cms_nav.json'),'utf8'));
const CMSD=Object.keys(CMS.nav).sort();
function cmsAt(d){let lo=0,hi=CMSD.length-1,best=null;while(lo<=hi){const m=(lo+hi)>>1;if(CMSD[m]<=d){best=CMSD[m];lo=m+1}else hi=m-1}return best?CMS.nav[best]:null;}

const TKS=EGXD.stocks.map(s=>s.t);
const SECTOR={},CAP={};
EGXD.stocks.forEach(s=>{SECTOR[s.t]=s.sector;CAP[s.t]=s.cap;});

const cal=EGXD.dates.slice();
Object.keys(prices.days).filter(d=>d>cal[cal.length-1]).sort().forEach(d=>cal.push(d));
const N_CAL=cal.length;

const raw={},vol={};
TKS.forEach(t=>{
  const x=EGXD.px[t]||{};
  raw[t]=cal.map((d,i)=>{
    if(i<EGXD.dates.length) return x.c&&x.c[i]>0?x.c[i]:null;
    const row=prices.days[d]&&prices.days[d].s&&prices.days[d].s[t];
    return row&&row.c>0?row.c:null;
  });
  vol[t]=cal.map((d,i)=>{
    if(i<EGXD.dates.length) return x.v&&x.v[i]>0?x.v[i]:0;
    const row=prices.days[d]&&prices.days[d].s&&prices.days[d].s[t];
    return row&&row.v>0?row.v:0;
  });
});

/* ---------- تعديل الأحداث المؤسسية زي baseHist ---------- */
const events={};
TKS.forEach(t=>{events[t]=EGXD.ce.concat(EGXD.pxadj||[]).filter(e=>e.t===t).map(e=>{
  let ln=0;
  if(e.cpn>0){let pr=null;for(let i=N_CAL-1;i>=0;i--){if(cal[i]<e.d&&raw[t][i]>0){pr=raw[t][i];break}}
    ln=pr?Math.log(pr/(pr-e.cpn)):0;}
  else if(e.k>0) ln=Math.log(e.k);
  return {d:e.d,ln};
})});

const adj={};
TKS.forEach(t=>{
  adj[t]=cal.map((d,i)=>{
    if(raw[t][i]==null) return null;
    let R=0;events[t].forEach(e=>{if(e.d>d)R+=e.ln});
    return raw[t][i]/Math.exp(R);
  });
});

// سعر التقييم: آخر إغلاق صالح (تعليق التداول مايصفّرش قيمة المركز)
const mark={};
TKS.forEach(t=>{let last=null;mark[t]=adj[t].map(v=>{if(v>0)last=v;return last;});});

/* ---------- تاريخ 2019 (خام) ---------- */
const PRE={};
TKS.forEach(t=>{
  const a=(h19.s[t]||{}).c||[];
  const off=a.length-N_CAL; // ممكن يكون سالب لو السلسلة بتبدأ جوه نافذة التطبيق (BONY)
  const last=raw[t][N_CAL-1];
  if(last!=null&&Math.abs(a[a.length-1]-last)>0.02)
    console.error('تحذير: عدم تطابق نهاية '+t,a[a.length-1],last);
  // hist2019 معدّل بنفس أساس سلسلة التطبيق (متحقق: POUL 3.6773 عند 19/2/2025 = 16.49 ÷ معامل الدمج والكوبون)
  const preLen=Math.max(0,off);
  PRE[t]={pre:a.slice(0,preLen),off};
});
// السعر المعدّل عند فهرس التقويم i (سالب = قبل 19/2/2025)
function adjAt(t,i){
  if(i<0){const {pre,off}=PRE[t];const v=pre[off+i];return v!=null?v:null;}
  const v=adj[t][i];
  return v!=null?v:null;
}

/* ---------- المؤشر ---------- */
const idx100=EGXD.idx.EGX100.slice();
Object.keys(prices.days).filter(d=>d>EGXD.dates[EGXD.dates.length-1]).sort()
  .forEach(d=>{const r=prices.days[d].i&&prices.days[d].i.EGX100;idx100.push(r>0?r:null)});
// خلية مؤشر ناقصة (2025-07-06) تُحمل من آخر قيمة صالحة
for(let i=1;i<idx100.length;i++) if(!(idx100[i]>0)) idx100[i]=idx100[i-1];

/* ---------- القوة النسبية والمؤهلية ---------- */
const RSW=125;
function stockRet(t,i){
  const a=adjAt(t,i),b=adjAt(t,i-RSW);
  if(!(a>0&&b>0))return null;
  return a/b-1;
}
function mktRet(i,proxyAll){
  if(!proxyAll&&i>=RSW&&idx100[i]>0&&idx100[i-RSW]>0) return idx100[i]/idx100[i-RSW]-1;
  const rs=[];TKS.forEach(t=>{const r=stockRet(t,i);if(r!=null)rs.push(r)});
  return rs.length>=10?rs.reduce((a,b)=>a+b,0)/rs.length:null;
}
function rsDiff(t,i,proxyAll){
  const s=stockRet(t,i),m=mktRet(i,proxyAll);
  if(s==null||m==null)return null;
  return s-m;
}
function eligible(t,i){
  if(!(adj[t][i]>0))return false;
  let cnt=0;for(let k=i-RSW;k<=i;k++){const v=adjAt(t,k);if(v>0)cnt++;}
  if(cnt<RSW+1)return false;
  const vs=vol[t].slice(Math.max(0,i-19),i+1).filter(v=>v>0);
  if(vs.length<1)return false;
  return vs.reduce((a,b)=>a+b,0)/vs.length>=200000;
}
function inReview(t,i){
  let mn=Infinity;
  for(let k=i-126;k<i;k++){const v=adjAt(t,k);if(v>0&&v<mn)mn=v;}
  if(!isFinite(mn))return false;
  return adj[t][i]<mn;
}

/* ---------- المحرك ---------- */
const FEE_FIX=5, FEE_PCT=0.0013;
const MIN_TRADE=877, MIN_ENTRY=1500;
const STOCK_CAP=0.35, SECTOR_CAP=0.40;
const CLOUD_ANNUAL=0.1703; // كلاود شريعة: عائد سنوي معلن 15/11/2026 — ثابت، مش سلسلة تاريخية

function decisionSet(i0,end){
  const s=new Set();let lastM=null;
  for(let i=i0;i<=end;i++){const m=cal[i].slice(0,7);if(m!==lastM){s.add(i);lastM=m;}}
  return s;
}

function run(opts){
  const N=opts.N, startDate=opts.start||'2025-02-19', proxyAll=!!opts.proxyAll;
  const feeFix=opts.feeFix!=null?opts.feeFix:FEE_FIX, feePct=opts.feePct!=null?opts.feePct:FEE_PCT;
  const useAppCaps=opts.useAppCaps!==false, cloud=opts.cloud!==false;
  const reviewMode=opts.reviewMode||'low126', entryCap=opts.entryCap||null;
  let blockedReview=0, blockedCap=0;
  const feeOf=a=>feeFix+feePct*a;
  const i0=cal.indexOf(startDate), end=N_CAL-1;
  const decide=decisionSet(i0,end);
  let cash=0,hold={},trades=[],cashMonths=0,months=0,deposits=0,lastAccr=i0;
  let twr=1,peak=1,dd=0,prevEq=null,cashShareSum=0,cashShareN=0,ddDate=null,ddPeak=null,peakDate=null;
  const log=[];

  for(let i=i0;i<=end;i++){
    const d=cal[i];
    let dep=0;
    if(cloud&&cash>0&&i>lastAccr){
      const days=(new Date(d)-new Date(cal[lastAccr]))/86400000;
      cash*=Math.pow(1+CLOUD_ANNUAL,days/365);
    }
    lastAccr=i;

    const val=()=>cash+Object.keys(hold).reduce((s,t)=>s+hold[t]*mark[t][i],0);

    if(decide.has(i)){
      dep=(i===i0)?10000:2000;
      cash+=dep;deposits+=dep;months++;
      const targetOf=t=>Math.min(1/N,(useAppCaps&&CAP[t])?CAP[t]:STOCK_CAP);
      const targetW=1/N;
      // 1) تعزيز المراكز تحت الوزن المستهدف
      for(let pass=0;pass<N+2;pass++){
        const Vc0=val();
        const rows=Object.keys(hold).map(t=>({t,gap:targetOf(t)-hold[t]*mark[t][i]/Vc0}))
          .filter(r=>r.gap>0).sort((a,b)=>b.gap-a.gap);
        let done=false;
        for(const r of rows){
          if(!eligible(r.t,i))continue;
          if(reviewMode!=='none'&&inReview(r.t,i)){blockedReview++;continue;}
          const Vc=val(),px=adj[r.t][i];
          const capT=useAppCaps&&CAP[r.t]?CAP[r.t]:STOCK_CAP;
          let amt=Math.min(cash,targetOf(r.t)*Vc-hold[r.t]*px);
          if(amt<MIN_TRADE)continue;
          const before=amt;
          amt=Math.min(amt,capT*Vc-hold[r.t]*px);
          if(amt<before)blockedCap++;
          if(amt<MIN_TRADE)continue;
          const sec=SECTOR[r.t];let secVal=0;
          Object.keys(hold).forEach(t2=>{if(SECTOR[t2]===sec)secVal+=hold[t2]*mark[t2][i]});
          amt=Math.min(amt,SECTOR_CAP*Vc-secVal);
          if(amt<MIN_TRADE)continue;
          const f=feeOf(amt),q=Math.floor((amt-f)/px);
          if(q<1)continue;
          cash-=amt;hold[r.t]=(hold[r.t]||0)+q;
          trades.push({d,t:r.t,amt:+(q*px).toFixed(2),fee:+f.toFixed(2),px:+px.toFixed(3),q,kind:'تعزيز'});
          done=true;break;
        }
        if(!done)break;
      }
      if(process.env.DEBUG){
        const el=TKS.filter(t=>eligible(t,i));
        const cand=el.filter(t=>!hold[t]&&!inReview(t,i)).map(t=>({t,rs:rsDiff(t,i,proxyAll)})).filter(x=>x.rs!=null).sort((a,b)=>b.rs-a.rs);
        console.log('DBG',d,'eligible',el.length,'cand',cand.length,'top',cand.slice(0,3).map(x=>x.t+':'+(x.rs*100).toFixed(1)).join(','),'cash',Math.round(cash),'V',Math.round(val()));
      }
      // 2) دخول جديد من أعلى الترتيب بقوة نسبية موجبة
      for(let guard=0;guard<N+2;guard++){
        if(Object.keys(hold).length>=N)break;
        const Vc=val();
        let best=null;
        for(const t of TKS){
          if(hold[t])continue;
          if(!eligible(t,i))continue;
          if(reviewMode!=='none'&&inReview(t,i))continue;
          const rs=rsDiff(t,i,proxyAll);
          if(rs==null||rs<=0)continue;
          if(!best||rs>best.rs)best={t,rs};
        }
        if(!best)break;
        const px=adj[best.t][i];
        const capT=useAppCaps&&CAP[best.t]?CAP[best.t]:STOCK_CAP;
        let amt=Math.min(cash,targetOf(best.t)*Vc,capT*Vc);
        if(entryCap)amt=Math.min(amt,entryCap);
        const sec=SECTOR[best.t];let secVal=0;
        Object.keys(hold).forEach(t2=>{if(SECTOR[t2]===sec)secVal+=hold[t2]*mark[t2][i]});
        amt=Math.min(amt,SECTOR_CAP*Vc-secVal);
        if(amt<MIN_ENTRY)break;
        const f=feeOf(amt),q=Math.floor((amt-f)/px);
        if(q<1)break;
        cash-=amt;hold[best.t]=q;
        trades.push({d,t:best.t,amt:+(q*px).toFixed(2),fee:+f.toFixed(2),px:+px.toFixed(3),q,kind:'دخول',rs:+(rsDiff(best.t,i,proxyAll)*100).toFixed(1)});
      }
      if(cash>0.5)cashMonths++;
      log.push({d,cash:Math.round(cash),V:Math.round(val()),n:Object.keys(hold).length,
        held:Object.keys(hold).join(',')});
    }

    const eq=val();
    cashShareSum+=eq>0?cash/eq:0;cashShareN++;
    if(prevEq!=null){const r=(eq-dep)/prevEq-1;twr*=(1+r);if(twr>peak)peak=twr;const v=1-twr/peak;
      if(v>dd){dd=v;ddDate=d;ddPeak=peakDate;}}
    if(twr>=peak)peakDate=d;
    prevEq=eq;
  }

  const finalEq=prevEq;
  const flows=[{d:cal[i0],v:-10000}];
  Array.from(decide).filter(i=>i>i0).forEach(i=>flows.push({d:cal[i],v:-2000}));
  flows.push({d:cal[end],v:finalEq});
  const t0=new Date(flows[0].d);
  const npv=r=>flows.reduce((s,f)=>s+f.v/Math.pow(1+r,(new Date(f.d)-t0)/86400000/365),0);
  let lo=-0.95,hi=5,irr=null;
  if(npv(lo)>0&&npv(hi)<0){for(let k=0;k<200;k++){const mid=(lo+hi)/2;if(npv(mid)>0)lo=mid;else hi=mid;}irr=(lo+hi)/2;}
  const holdEnd=Object.keys(hold).map(t=>({t,q:hold[t],val:+(hold[t]*mark[t][end]).toFixed(0),
    w:+(hold[t]*mark[t][end]/finalEq*100).toFixed(1)})).sort((a,b)=>b.val-a.val);
  return {N,startDate,proxyAll,deposits,final:+finalEq.toFixed(0),profit:+(finalEq-deposits).toFixed(0),
    retPct:+((finalEq/deposits-1)*100).toFixed(1),twrPct:+((twr-1)*100).toFixed(1),irr:irr==null?null:+(irr*100).toFixed(1),
    maxDD:+(dd*100).toFixed(1),trades:trades.length,entries:trades.filter(x=>x.kind==='دخول').length,
    adds:trades.filter(x=>x.kind==='تعزيز').length,cashMonths,months,
    cashEnd:+cash.toFixed(0),cashEndPct:+(cash/finalEq*100).toFixed(1),
    avgCashPct:+(cashShareSum/cashShareN*100).toFixed(1),
    invested:+trades.reduce((s,x)=>s+x.amt,0).toFixed(0),
    fees:+trades.reduce((s,x)=>s+x.fee,0).toFixed(0),
    blockedReview,blockedCap,ddDate,ddPeak,
    capSum:+(Object.keys(hold).reduce((s,t)=>s+(useAppCaps&&CAP[t]?CAP[t]:STOCK_CAP),0)*100).toFixed(0),
    holdEnd,tradeLog:trades,log};
}

/* ---------- المراجع ---------- */
function bench(kind,startDate){
  const i0=cal.indexOf(startDate||'2025-02-19'),end=N_CAL-1;
  const decide=decisionSet(i0,end);
  let cash=0,u=0,deposits=0,prevEq=null,twr=1,peak=1,dd=0;
  for(let i=i0;i<=end;i++){
    const d=cal[i];let dep=0;
    if(kind==='cloud'&&cash>0&&i>i0){const days=(new Date(d)-new Date(cal[i-1]))/86400000;cash*=Math.pow(1+CLOUD_ANNUAL,days/365);}
    if(decide.has(i)){
      dep=(i===i0)?10000:2000;deposits+=dep;
      if(kind==='cloud')cash+=dep;
      else if(kind==='idx'){if(idx100[i]>0)u+=dep/idx100[i];else cash+=dep;}
      else if(kind==='cms'){const nav=cmsAt(d);if(nav>0)u+=dep/nav;else cash+=dep;}
      else {u+=dep;} // ew32
    }
    let eq;
    if(kind==='cloud')eq=cash;
    else if(kind==='idx')eq=u*(idx100[i]||0)+cash;
    else if(kind==='cms'){const nav=cmsAt(d);eq=u*(nav||0)+cash;}
    else{
      let r=0,c=0;
      if(i>i0){TKS.forEach(t=>{const a=adj[t][i],b=adj[t][i-1];if(a>0&&b>0){r+=a/b-1;c++;}});}
      const rr=c?r/c:0;
      u*=(1+rr);
      eq=u;
    }
    if(prevEq!=null){const r2=(eq-dep)/prevEq-1;twr*=(1+r2);if(twr>peak)peak=twr;const v=1-twr/peak;if(v>dd)dd=v;}
    prevEq=eq;
  }
  const finalEq=prevEq;
  return {kind,deposits,final:+finalEq.toFixed(0),profit:+(finalEq-deposits).toFixed(0),
    retPct:+((finalEq/deposits-1)*100).toFixed(1),twrPct:+((twr-1)*100).toFixed(1),maxDD:+(dd*100).toFixed(1)};
}

const i0=cal.indexOf('2025-02-19');
const depCount=decisionSet(i0,N_CAL-1).size;
const out={period:[cal[i0],cal[N_CAL-1]],sessions:N_CAL-i0,
  deposits:10000+2000*(depCount-1),depCount,runs:{},bench:{}};
[3,4,5].forEach(N=>{out.runs['N'+N]=run({N})});
[3,5].forEach(N=>{out.runs['N'+N+'_flatcap']=run({N,useAppCaps:false})});
[3,5].forEach(N=>{out.runs['N'+N+'_appfee']=run({N,feeFix:3.63,feePct:0.0018})});
[3,5].forEach(N=>{out.runs['N'+N+'_noreview']=run({N,reviewMode:'none'})});
[3,5].forEach(N=>{out.runs['N'+N+'_entry2000']=run({N,entryCap:2000})});
out.bench.cms=bench('cms');out.bench.cloud=bench('cloud');out.bench.idx=bench('idx');out.bench.ew32=bench('ew32');
fs.writeFileSync(path.join(ROOT,'alloc_test_results.json'),JSON.stringify(out,null,1));

const row=r=>`${String(r.N||r.kind).padEnd(12)} | ${String(r.retPct+'%').padStart(7)} | ${String(r.profit).padStart(7)} | ${String(r.irr==null?'-':r.irr+'%').padStart(6)} | ${String(r.maxDD+'%').padStart(6)} | ${String(r.trades==null?'-':r.trades).padStart(3)} | ${String(r.cashMonths==null?'-':r.cashMonths+'/'+r.months).padStart(6)} | ${String(r.avgCashPct==null?'-':r.avgCashPct+'%').padStart(6)}`;
console.log('الفترة',out.period.join(' → '),'| جلسات',out.sessions,'| إيداعات',out.deposits,'| قرارات',depCount);
console.log('name         | return  |  profit |    IRR |  maxDD | trd | cashMo | avgCash');
Object.entries(out.runs).forEach(([k,v])=>console.log(row(Object.assign({N:k},v))));
['cms','cloud','idx','ew32'].forEach(k=>console.log(row(out.bench[k])));
