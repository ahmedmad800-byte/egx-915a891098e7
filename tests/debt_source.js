// يختبر كتلة الدين في addFund من index.html نفسها (مش نسخة): المقارنة سنة بسنة من نفس النوع،
// صافي النقد بالكلام بدل المضاعف، ومفيش كسر من غير ما القاعدة تتكتب. تشغيل: node tests/debt_source.js
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
function grab(re,label){const m=html.match(re);if(!m)throw new Error('مش لاقي '+label);return m[0];}
const helpers=[
  grab(/const PR_DROP=[^\n]*\n/,'PR_DROP'),
  grab(/const isN=x=>[^\n]*\n/,'isN'),
  grab(/const FNUM=v=>[^\n]*\n/,'FNUM'),
  grab(/const fmt=\(n,d\)=>\{[^\n]*\n/,'fmt'),
  grab(/const DMY=d=>\{[^\n]*\n/,'DMY'),
  grab(/const FQ=q=>\{[^\n]*\n/,'FQ')
].join('');
const i0=html.indexOf('const F=window.FUND&&window.FUND.s&&window.FUND.s[tk],ps=');
const i1=html.indexOf('return out}',html.indexOf('// شرط الأرباح',i0))+10;
if(i0<0||i1<0)throw new Error('مش لاقي كتلة الدين في addFund');
const debtBlock=html.slice(i0,i1);
if(!/out\.debt>=2/.test(debtBlock))throw new Error('سطر كسر الدين مش جوه الكتلة');
const body=new Function('tk','out','window',helpers+debtBlock);

const FUND=JSON.parse(fs.readFileSync(path.join(root,'p/7720a1c09b6aea13dc735626/fundamentals.json'),'utf8'));
const S=FUND.s||FUND;
function run(tk,fund,extra){
  const out={rev:null,revLab:null,ni:null,niLab:null,divCut:null,divNote:'',debt:null,debtNote:'',breaks:[]};
  if(extra)Object.keys(extra).forEach(k=>{out[k]=extra[k]});
  return body(tk,out,{FUND:{s:{[tk]:fund}}});
}
let pass=0,fail=[];
const ok=(c,msg)=>{if(c)pass++;else fail.push(msg)};
const hasDebtBreak=o=>o.breaks.some(b=>/الدين/.test(b));

// 1) الأسماء اللي كانت بتطلع كسر دين غلط وهي صافي نقد: AMOC 3.13× و TMGH 4.25× و POUL 2.28×
[['AMOC',3.13],['TMGH',4.25],['POUL',2.28]].forEach(([tk,oldRatio])=>{
  const o=run(tk,S[tk]);
  ok(o.debtNetCash===true,tk+': المفروض يتقرأ صافي نقد');
  ok(o.debt===null,tk+': مفيش مضاعف على صافي نقد (كان '+oldRatio+'×)');
  ok(!hasDebtBreak(o),tk+': مفيش كسر دين من صافي نقد');
  ok(/صافي نقدي/.test(o.debtNote),tk+': النوت بيقول صافي نقدي بالكلام');
  ok(!/NaN|undefined|Infinity/.test(o.debtNote),tk+': النوت فيه رقم بايظ');
});

// 2) شركة عليها دين فعلي ومقارنة سنوية متجاورة: JUFO
const j=run('JUFO',S.JUFO);
ok(j.debtNetCash!==true,'JUFO: مش صافي نقد');
ok(Math.abs(j.debt-7104.47/3826.56)<1e-9,'JUFO: النسبة من سنوي مقابل سنوي');
ok(j.debt<2,'JUFO: أقل من 2× فمفيش كسر');
ok(!hasDebtBreak(j),'JUFO: مفيش كسر تحت 2×');
ok(/من 3,827 إلى 7,104/.test(j.debtNote),'JUFO: النوت بيقول القاعدة (من كام لكام)');
ok(/سنوي مقابل سنوي/.test(j.debtNote),'JUFO: النوع مكتوب');
ok(/مرحلي مش داخل المقارنة/.test(j.debtNote),'JUFO: الرقم الأحدث المرحلي مكتوب ومستبعد من المقارنة');

// 3) سنتين مش ورا بعض: CPCI (2024 و 2021)
const c=run('CPCI',S.CPCI);
ok(c.debt===null,'CPCI: مفيش نسبة من سنتين مش متجاورين');
ok(/مش ورا بعض/.test(c.debtNote),'CPCI: النوت بيشرح ليه مفيش مقارنة');
ok(/2024|2021/.test(c.debtNote),'CPCI: النوت بيسمي السنتين');
ok(!hasDebtBreak(c),'CPCI: مفيش كسر');

// 4) بنك: ADIB
const a=run('ADIB',S.ADIB);
ok(a.debt===null&&/البنوك/.test(a.debtNote),'ADIB: البنوك مش بيتقاس عليها الدين');

// 5) تركيبات: كسر حقيقي فوق 2× لازم يقول القاعدة
const syn=(q,ps,kind)=>({kind:kind||'nonbank',quarterly:q,periods:ps});
const o1=run('X1',syn({total_debt_latest:500,cash_latest:100,net_debt_latest:400,latest_q_end:'30-Sep-2026'},
  [{end:'2025-12-31',total_debt:500},{end:'2024-12-31',total_debt:200}]));
ok(Math.abs(o1.debt-2.5)<1e-9,'X1: النسبة 2.5×');
ok(hasDebtBreak(o1),'X1: كسر فوق 2×');
ok(/من 200 إلى 500/.test(o1.breaks[0]),'X1: الكسر بيقول قاعدة المقارنة');
ok(/من 200 إلى 500/.test(o1.debtNote),'X1: النوت بيقول قاعدة المقارنة');

// 6) سنة المقارنة بدين صفر ومفيش صافي نقد مسجل
const o2=run('X2',syn({total_debt_latest:80,cash_latest:10,net_debt_latest:70,latest_q_end:'30-Sep-2026'},
  [{end:'2025-12-31',total_debt:80},{end:'2024-12-31',total_debt:0}]));
ok(o2.debt===null&&/مفيش دين في سنة المقارنة/.test(o2.debtNote),'X2: قسمة على صفر ممنوعة ومكتوب ليه');

// 7) فترة واحدة + رقم واسع
const o3=run('X3',syn({total_debt_latest:120,cash_latest:20,net_debt_latest:100,latest_q_end:'30-Jun-2026'},
  [{end:'2025-12-31',total_debt:110}]));
ok(o3.debt===null,'X3: مفيش نسبة من رقم واحد');
ok(/الأحدث 120 مليون/.test(o3.debtNote),'X3: النوت بيقول الرقم الأحدث الواسع');

// 8) مفيش أي دين
const o4=run('X4',syn({},[{end:'2025-12-31'},{end:'2024-12-31'}]));
ok(o4.debt===null&&/مفيش رقمين دين/.test(o4.debtNote),'X4: مفيش بيانات = مفيش نسبة ومكتوب ليه');

// 9) مفيش كسر دين على أي اسم حقيقي من غير قاعدة مكتوبة، ومفيش رقم بايظ في أي نوت
Object.keys(S).forEach(tk=>{
  const o=run(tk,S[tk]);
  if(/NaN|undefined|Infinity/.test(String(o.debtNote)))fail.push(tk+': النوت فيه رقم بايظ');
  if(hasDebtBreak(o)){const b=o.breaks.find(x=>/الدين/.test(x));
    if(!/من [\d,]+ إلى [\d,]+/.test(b))fail.push(tk+': كسر دين من غير ما القاعدة تتكتب');}
});
ok(true,'مسح كل الأسماء');

// 10) قاعدة الأرباح: أي واحد من التلاتة كسر لوحده، من غير شرط تأكيد (تصحيح main 9 Dec)
const pool={quarterly:{total_debt_latest:100,cash_latest:10,net_debt_latest:90,latest_q_end:'2026-09-30'},
  periods:[{end:'2025-12-31',total_debt:100},{end:'2024-12-31',total_debt:95}]};
const poul=run('POUL',S.POUL,{rev:0.10,ni:-0.39,niLab:'9 أشهر 2026 مقابل 9 أشهر 2025'});
ok(poul.state==='failed','POUL: نزول الربح 39% لوحده = failed');
ok(/الأرباح نزلت 39\.0%/.test(poul.breaks[0]||''),'POUL: الكسر بيقول نسبة نزول الربح');
ok(/الحد 15%/.test(poul.breaks[0]||''),'POUL: الكسر بيقول الحد');
const p20=run('Y1',pool,{rev:0.10,ni:-0.20,niLab:'سنة'});
ok(p20.state==='failed','Y1: نزول 20% من غير أي كسر تاني = failed');
ok(/الأرباح نزلت 20\.0%/.test(p20.breaks[0]||''),'Y1: كسر الأرباح موجود لوحده');
const p10=run('Y2',pool,{rev:0.10,ni:-0.10,niLab:'سنة'});
ok(p10.state==='met','Y2: نزول 10% مش كسر');
ok(!/الأرباح/.test(p10.breaks.join(' ')),'Y2: مفيش كسر أرباح تحت الحد');
const p15=run('Y3',pool,{rev:0.10,ni:-0.15,niLab:'سنة'});
ok(p15.state==='failed','Y3: 15% بالظبط كسر (الحد شامل)');

console.log('نجح '+pass+' فحص'+(fail.length?' · فشل '+fail.length:''));
fail.forEach(f=>console.log('  ✗ '+f));
process.exit(fail.length?1:0);
