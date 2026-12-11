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


/* ================= قواعد الخروج ================= */
const QALL=JSON.parse(fs.readFileSync(path.join(P,'quarterly_all.json'),'utf8'));
const LAG_DAYS=45; // افتراض: القوائم تظهر بعد 45 يوم من نهاية الفترة
const detEv={};
TKS.forEach(t=>{
  const qs=((QALL[t]||{}).periods||[]).filter(q=>q.row_usable&&q.months===3&&q.key_items&&q.key_items.net_income&&q.key_items.net_income.value!=null);
  const byEnd={};qs.forEach(q=>{byEnd[q.period_end]=q;});
  const ev=[];
  qs.forEach(q=>{
    const p=q.period_end.split('-');
    const prevEnd=p[0]-1+'-'+p[1]+'-'+p[2];
    const b=byEnd[prevEnd];if(!b)return;
    const a=q.key_items.net_income.value, bb=b.key_items.net_income.value;
    if(!(bb>0))return; // قاعدة موجبة فقط؛ التحول من خسارة لربح أو العكس مش محسوب هنا
    const d0=new Date(q.period_end+'T00:00:00Z');d0.setUTCDate(d0.getUTCDate()+LAG_DAYS);
    ev.push({eff:d0.toISOString().slice(0,10),chg:a/bb-1,q:q.period_end});
  });
  ev.sort((x,y)=>x.eff<y.eff?-1:1);
  detEv[t]=ev;
});
function deteriorating(t,d){
  const ev=detEv[t]||[];let flag=false;
  for(const e of ev){if(e.eff<=d)flag=e.chg<=-0.15;else break;}
  return flag;
}

const SMA=[];{let s=0;for(let i=0;i<idx100.length;i++){s+=idx100[i]||0;if(i>=200)s-=idx100[i-200]||0;SMA.push(i>=199?s/200:null);}}

function low126(t,i){let mn=Infinity;for(let k=i-126;k<i;k++){const v=adjAt(t,k);if(v>0&&v<mn)mn=v;}return isFinite(mn)?mn:null;}

function runX(opts){
  const N=opts.N||5, mode=opts.mode||'none';
  const R=Object.assign({e1:1,e2:1,e3:1,e4:1},opts.rules||{});
  const feeFix=opts.feeFix!=null?opts.feeFix:FEE_FIX, feePct=opts.feePct!=null?opts.feePct:FEE_PCT;
  const feeOf=a=>feeFix+feePct*a;
  const i0=cal.indexOf(opts.start||'2025-02-19'),end=N_CAL-1,decide=decisionSet(i0,end);
  let cash=0,hold={},deposits=0,months=0,cashMonths=0,lastAccr=i0;
  let twr=1,peak=1,dd=0,prevEq=null,cashShareSum=0,cashShareN=0;
  const trades=[],pending={};let pendingLiq=0,liqPend=false,halt=false,haltSessions=0,e4Events=0,reentries=0;
  const soldAt={};
  const val=()=>cash+Object.keys(hold).reduce((s,t)=>s+hold[t].q*mark[t][iCur],0);
  let iCur=i0;

  for(let i=i0;i<=end;i++){
    iCur=i;const d=cal[i];let dep=0;
    if(cash>0&&i>lastAccr){const days=(new Date(d)-new Date(cal[lastAccr]))/86400000;cash*=Math.pow(1+CLOUD_ANNUAL,days/365);}
    lastAccr=i;
    if(halt){haltSessions++;if(idx100[i]>0&&SMA[i]&&idx100[i]>SMA[i])halt=false;}

    // قرار شهري
    if(decide.has(i)){
      dep=(i===i0)?10000:2000;cash+=dep;deposits+=dep;months++;
      if(!halt){
        const targetOf=t=>Math.min(1/N,(CAP[t]||STOCK_CAP));
        for(let pass=0;pass<N+2;pass++){
          const Vc0=val();
          const rows=Object.keys(hold).map(t=>({t,gap:targetOf(t)-hold[t].q*mark[t][i]/Vc0})).filter(r=>r.gap>0).sort((a,b)=>b.gap-a.gap);
          let done=false;
          for(const r of rows){
            if(!eligible(r.t,i))continue;
            if(inReview(r.t,i)||(R.e3&&deteriorating(r.t,cal[i])))continue;
            const Vc=val(),px=adj[r.t][i];if(!(px>0))continue;
            let amt=Math.min(cash,targetOf(r.t)*Vc-hold[r.t].q*px);
            if(amt<MIN_TRADE)continue;
            amt=Math.min(amt,(CAP[r.t]||STOCK_CAP)*Vc-hold[r.t].q*px);
            if(amt<MIN_TRADE)continue;
            const sec=SECTOR[r.t];let sv=0;Object.keys(hold).forEach(t2=>{if(SECTOR[t2]===sec)sv+=hold[t2].q*mark[t2][i]});
            amt=Math.min(amt,SECTOR_CAP*Vc-sv);
            if(amt<MIN_TRADE)continue;
            const f=feeOf(amt),q=Math.floor((amt-f)/px);if(q<1)continue;
            cash-=amt;hold[r.t]=hold[r.t]||{q:0,cost:0};hold[r.t].q+=q;hold[r.t].cost+=amt;
            trades.push({d,t:r.t,kind:'تعزيز',amt:+(q*px).toFixed(0),fee:+f.toFixed(2),px:+px.toFixed(3),q});
            done=true;break;
          }
          if(!done)break;
        }
        for(let g=0;g<N+2;g++){
          if(Object.keys(hold).length>=N)break;
          const Vc=val();let best=null;
          for(const t of TKS){
            if(hold[t])continue;
            if(!eligible(t,i)||inReview(t,i)||(R.e3&&deteriorating(t,cal[i])))continue;
            const rs=rsDiff(t,i,false);if(rs==null||rs<=0)continue;
            if(!best||rs>best.rs)best={t,rs};
          }
          if(!best)break;
          const px=adj[best.t][i];
          let amt=Math.min(cash,Math.min(1/N,(CAP[best.t]||STOCK_CAP))*Vc,(CAP[best.t]||STOCK_CAP)*Vc);
          const sec=SECTOR[best.t];let sv=0;Object.keys(hold).forEach(t2=>{if(SECTOR[t2]===sec)sv+=hold[t2].q*mark[t2][i]});
          amt=Math.min(amt,SECTOR_CAP*Vc-sv);
          if(amt<MIN_ENTRY)break;
          const f=feeOf(amt),q=Math.floor((amt-f)/px);if(q<1)break;
          cash-=amt;hold[best.t]={q,cost:amt};
          if(soldAt[best.t])reentries++;
          trades.push({d,t:best.t,kind:'دخول',amt:+(q*px).toFixed(0),fee:+f.toFixed(2),px:+px.toFixed(3),q});
        }
      }
      if(cash>0.5)cashMonths++;
    }

    // قواعد الخروج عند إغلاق الجلسة
    if(mode!=='none'){
      const sellAll=(why)=>{Object.keys(hold).forEach(t=>{const px=adj[t][i];if(!(px>0))return;const amt=hold[t].q*px,f=feeOf(amt);cash+=amt-f;
        trades.push({d,t,kind:'بيع',why,amt:+amt.toFixed(0),fee:+f.toFixed(2),px:+px.toFixed(3),q:hold[t].q});soldAt[t]=d;delete hold[t];pending[t]=undefined;});
        halt=true;e4Events++;};
      if(R.e4&&Object.keys(hold).length){
        const ddn=1-twr/peak;
        if(ddn>=0.15){
          if(mode==='auto')sellAll('E4');
          else{
            if(!liqPend){liqPend=true;pendingLiq=0;}
            else{pendingLiq++;if(pendingLiq>=(mode==='c1'?1:2)){sellAll('E4');liqPend=false;pendingLiq=0;}}
          }
        } else {liqPend=false;pendingLiq=0;}
      }
      for(const t of Object.keys(hold)){
        const px=adj[t][i];if(!(px>0))continue;
        const avg=hold[t].cost/hold[t].q;
        const trig=[];
        if(R.e1&&((hold[t].cost-hold[t].q*px)>=1000||px<=avg*0.85))trig.push('E1');
        if(R.e2){
          const lv=low126(t,i);
          if(lv&&px<lv){
            const s5=adjAt(t,i)/adjAt(t,i-5)-1, m5=idx100[i]/idx100[i-5]-1;
            if(s5-m5<0)trig.push('E2'); // الكسر خاص بالسهم مش بالسوق
          }
        }
        if(R.e3&&deteriorating(t,cal[i]))trig.push('E3');
        if(!trig.length){pending[t]=undefined;continue;}
        if(mode==='auto'){
          const amt=hold[t].q*px,f=feeOf(amt);cash+=amt-f;
          trades.push({d,t,kind:'بيع',why:trig.join('+'),amt:+amt.toFixed(0),fee:+f.toFixed(2),px:+px.toFixed(3),q:hold[t].q});
          soldAt[t]=d;delete hold[t];pending[t]=undefined;
        }else{
          const need=mode==='c1'?1:2;
          if(!pending[t])pending[t]={n:0,why:trig.join('+')};
          else{pending[t].n++;if(pending[t].n>=need){
            const amt=hold[t].q*px,f=feeOf(amt);cash+=amt-f;
            trades.push({d,t,kind:'بيع',why:pending[t].why,amt:+amt.toFixed(0),fee:+f.toFixed(2),px:+px.toFixed(3),q:hold[t].q});
            soldAt[t]=d;delete hold[t];pending[t]=undefined;
          }}
        }
      }
    }

    const eq=val();cashShareSum+=eq>0?cash/eq:0;cashShareN++;
    if(prevEq!=null){const r2=(eq-dep)/prevEq-1;twr*=(1+r2);if(twr>peak)peak=twr;const v=1-twr/peak;if(v>dd)dd=v;}
    prevEq=eq;
  }
  const finalEq=prevEq;
  const sells=trades.filter(x=>x.kind==='بيع');
  const flows=[{d:cal[i0],v:-10000}];
  Array.from(decide).filter(i=>i>i0).forEach(i=>flows.push({d:cal[i],v:-2000}));
  flows.push({d:cal[end],v:finalEq});
  const t0=new Date(flows[0].d);
  const npv=r=>flows.reduce((s,f)=>s+f.v/Math.pow(1+r,(new Date(f.d)-t0)/86400000/365),0);
  let lo=-0.95,hi=5,irr=null;
  if(npv(lo)>0&&npv(hi)<0){for(let k=0;k<200;k++){const mid=(lo+hi)/2;if(npv(mid)>0)lo=mid;else hi=mid;}irr=(lo+hi)/2;}
  const byRule={};sells.forEach(s=>{(s.why||'').split('+').forEach(r=>{byRule[r]=(byRule[r]||0)+1})});
  return {mode,N,rules:R,deposits,final:+finalEq.toFixed(0),profit:+(finalEq-deposits).toFixed(0),
    retPct:+((finalEq/deposits-1)*100).toFixed(1),twrPct:+((twr-1)*100).toFixed(1),
    irr:irr==null?null:+(irr*100).toFixed(1),maxDD:+(dd*100).toFixed(1),
    trades:trades.length,buys:trades.filter(x=>x.kind!=='بيع').length,sells:sells.length,byRule,
    sellFees:+sells.reduce((s,x)=>s+x.fee,0).toFixed(0),allFees:+trades.reduce((s,x)=>s+x.fee,0).toFixed(0),
    cashMonths,months,avgCashPct:+(cashShareSum/cashShareN*100).toFixed(1),cashEnd:+cash.toFixed(0),
    e4Events,haltSessions,reentries,sellDates:sells.map(x=>x.d+' '+x.t+' '+x.why),
    holdEnd:Object.keys(hold).map(t=>({t,q:hold[t].q,val:+(hold[t].q*mark[t][end]).toFixed(0)})).sort((a,b)=>b.val-a.val),
    tradeLog:trades};
}

const out2={period:[cal[cal.indexOf('2025-02-19')],cal[N_CAL-1]],runs:{},robust:[]};
['2025-02-19','2025-05-04','2025-08-03','2025-11-02','2026-02-01'].forEach(st=>{
  const rec={start:st};
  ['none','auto','c1','c2'].forEach(m=>{
    const r=runX({mode:m,start:st,rules:m==='none'?{e1:0,e2:0,e3:0,e4:0}:undefined});
    rec[m]={ret:r.retPct,dd:r.maxDD,sells:r.sells};
  });
  out2.robust.push(rec);
});
out2.runs.none=runX({mode:'none',rules:{e1:0,e2:0,e3:0,e4:0}});
out2.runs.auto=runX({mode:'auto'});
out2.runs.c1=runX({mode:'c1'});
out2.runs.c2=runX({mode:'c2'});
out2.runs.onlyE1=runX({mode:'auto',rules:{e1:1,e2:0,e3:0,e4:0}});
out2.runs.onlyE2=runX({mode:'auto',rules:{e1:0,e2:1,e3:0,e4:0}});
out2.runs.onlyE3=runX({mode:'auto',rules:{e1:0,e2:0,e3:1,e4:0}});
out2.runs.onlyE4=runX({mode:'auto',rules:{e1:0,e2:0,e3:0,e4:1}});
fs.writeFileSync(path.join(ROOT,'alloc_exit_results.json'),JSON.stringify(out2,null,1));
const row=r=>`${String(r.mode).padEnd(7)} | ${String(r.retPct+'%').padStart(7)} | ${String(r.twrPct+'%').padStart(7)} | ${String(r.irr==null?'-':r.irr+'%').padStart(6)} | ${String(r.maxDD+'%').padStart(6)} | ${String(r.trades).padStart(3)} | ${String(r.sells).padStart(3)} | ${String(r.sellFees).padStart(4)} | ${String(r.avgCashPct+'%').padStart(6)} | ${String(JSON.stringify(r.byRule)).padEnd(30)}`;
console.log('mode    |    ret  |    TWR  |   IRR  |  maxDD | trd | sel | feeS | avgCsh | byRule');
Object.entries(out2.runs).forEach(([k,v])=>console.log(row(v)));
