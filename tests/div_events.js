/* اختبار: أحداث التوزيعات النقدية في EGXD.ce (فرع div-events)
   يتحقق أن كل حدث له تاريخ صالح، ومبلغ أو نسبة واحدة فقط، وأن المبلغ أقل من السعر الخام قبل تاريخ الاستحقاق،
   وأن معامل التعديل على أول شمعة مطابق للحساب اليدوي. لا يعدّل أي ملف. */
const fs=require('fs'),path=require('path');
const dir=path.join(__dirname,'..');
const src=fs.readFileSync(path.join(dir,'data.js'),'utf8');
const D=new Function(src+';return EGXD;')();
let pass=0,fail=0;
const ok=(c,m)=>{if(c){pass++}else{fail++;console.log('FAIL: '+m)}};
const dates=D.dates,px=D.px;
const priorClose=(t,d)=>{for(let i=dates.length-1;i>=0;i--){if(dates[i]<d&&px[t].c[i]>0)return px[t].c[i]}return null};
const factorAt=(t,d0)=>{let R=0;D.ce.concat(D.pxadj||[]).concat(D.div||[]).filter(e=>e.t===t).forEach(e=>{if(!(e.d>d0))return;let ln=0;
 if(e.cpn>0){const P=priorClose(t,e.d);ln=P?Math.log(P/(P-e.cpn)):0}else if(e.k>0)ln=Math.log(e.k);R+=ln});return Math.exp(R)};

ok(D.ce.length===4,'ce must stay the four original events, got '+D.ce.length);
ok((D.div||[]).length===62,'div length '+(D.div||[]).length+' (expected 62)');
const seen={};
D.div.forEach(e=>{
  ok(/^\d{4}-\d\d-\d\d$/.test(e.d||''),'bad date '+JSON.stringify(e));
  const hasC=typeof e.cpn==='number'&&e.cpn>0, hasK=typeof e.k==='number'&&e.k>0;
  ok(hasC!==hasK,'entry must have exactly one of cpn/k: '+JSON.stringify(e));
  const lbl=e.t+'|'+e.d+'|'+e.cpn;
  if(hasC){const P=priorClose(e.t,e.d);ok(P!=null,'no prior close for '+lbl);if(P!=null)ok(e.cpn<0.9*P,'cpn '+e.cpn+' vs price '+P+' for '+lbl)}
});
// الأحداث الأصلية الأربعة كما هي
[[ 'POUL','2026-09-27',null,3.6873],['POUL','2026-11-16',1.9,null],['MPCI','2026-11-26',17.5,null],['EGAL','2026-11-17',16,null]].forEach(([t,d,c,k])=>{
  const e=D.ce.find(x=>x.t===t&&x.d===d);
  ok(!!e,'missing original event '+t+' '+d);
  if(e){ok(e.cpn===c&&e.k===k,'original event changed '+t+' '+d+': '+JSON.stringify(e))}
});
// الأقساط: كل قسط صف مستقل على نفس تاريخ الاستحقاق
const mfpc=D.div.filter(e=>e.t==='MFPC'&&e.d==='2026-05-04').map(e=>e.cpn).sort((a,b)=>a-b);
ok(JSON.stringify(mfpc)===JSON.stringify([1,1,1.9386]),'MFPC instalments '+JSON.stringify(mfpc));
const orwe=D.div.filter(e=>e.t==='ORWE'&&e.d==='2026-05-18').map(e=>e.cpn);
ok(orwe.length===3&&orwe.every(x=>x===0.5),'ORWE instalments '+JSON.stringify(orwe));
const tmgh=D.div.filter(e=>e.t==='TMGH'&&e.d==='2026-05-19').map(e=>e.cpn);
ok(tmgh.length===2&&tmgh.every(x=>x===0.15),'TMGH instalments '+JSON.stringify(tmgh));
// POUL: الكوبون محوّل لقاعدة ما قبل الاندماج (×3.6873) — الاندماج مطبَّق مرة واحدة فقط
const poul=D.div.filter(e=>e.t==='POUL').map(e=>e.d+':'+(e.cpn||'k'+e.k));
ok(poul.includes('2026-04-27:0.330013'),'POUL coupon base '+JSON.stringify(poul));
ok(D.ce.filter(e=>e.t==='POUL'&&e.k>0).length===1&&!D.div.some(e=>e.t==='POUL'&&e.k>0),'POUL merger applied once, and not duplicated in div '+JSON.stringify(poul));
// JUFO: لا معامل منحة مضاف (السلسلة معدّلة في المصدر) والكوبون على القاعدة الحالية
ok(!D.div.some(e=>e.t==='JUFO'&&e.k>0),'JUFO must not carry a bonus factor in ce');
const jufo=D.div.find(e=>e.t==='JUFO'&&e.d==='2026-05-12');
ok(!!jufo&&jufo.cpn===0.32,'JUFO coupon on current base '+JSON.stringify(jufo));
// معامل التعديل على أول شمعة
// التوزيعات المقسّطة: كل قسط صف مستقل بنفس تاريخ الاستحقاق، والمجموع لازم يساوي الكوبون المعلن
const tot=(t,d)=>D.div.filter(e=>e.t===t&&e.d===d).reduce((s,e)=>s+(e.cpn||0),0);
[['AMOC','2025-10-13',0.8],['AMOC','2026-04-20',0.4],['MCQE','2025-06-24',1.0],['MCQE','2026-04-23',10.0],
 ['MFPC','2026-05-04',3.9386],['ORWE','2025-04-28',1.6],['ORWE','2026-05-18',1.5],['TMGH','2026-05-19',0.3],
 ['OLFI','2026-03-24',1.75],['EFID','2025-04-28',0.761986],['RMDA','2025-07-08',0.08036]].forEach(([t,d,v])=>{
  ok(Math.abs(tot(t,d)-v)<1e-5,'split total '+t+' '+d+' = '+tot(t,d).toFixed(6)+' expected '+v)});
const exp={OLFI:1.2128,MFPC:1.1764,AMOC:1.1713,CPCI:1.1038,MILS:1.0411,JUFO:1.0258,POUL:4.5957};
Object.keys(exp).forEach(t=>{const f=factorAt(t,dates[0]);ok(Math.abs(f-exp[t])<0.001,t+' factor '+f.toFixed(4)+' expected '+exp[t])});
console.log((fail?'FAILED ':'OK ')+pass+' passed, '+fail+' failed');
process.exit(fail?1:0);
