/* price_events_guard.js — قاعدة أحمد (10 ديسمبر 2026):
   أي حدث رأس مال بيوصل، السؤال الأول مش «أضيف معامل؟» — السؤال «الشريط بيوري هبوط مرجعي في اليوم ده ولا لأ؟».
   لو الشريط مافيهوش هبوط، مفيش معامل.

   الفحص اتجاهين على بيانات التطبيق نفسها:
   A) هبوط مرجعي في الشريط (≤ -20% على آخر إغلاق صالح) من غير حدث مسجّل في ce/pxadj ⇒ حدث ناقص التسجيل.
   B) حدث بمعامل k>0 مسجّل من غير هبوط في الشريط ⇒ خطر مضاعفة التعديل (السلسلة معدّلة أصلاً في المصدر).

   استثناءات مقصودة:
   - يوم السوق (≥4 أسهم هابطة ≥8% في نفس اليوم) مش حدث رأس مال.
   - الفراغات (null) بتتقارن بآخر إغلاق صالح، مش بالسطر اللي قبله، لأن وقف التداول بيخفي الهبوط.
   - الكوبونات النقدية بتتسجل كأحداث بأثرها (cpn)، مش بمعامل.

   التشغيل: node tools/price_events_guard.js
*/
const fs=require('fs'),path=require('path');
const ROOT=path.resolve(__dirname,'..');
const src=fs.readFileSync(path.join(ROOT,'data.js'),'utf8');
const m=src.match(/const EGXD=(\{[\s\S]*?\});\n/);
if(!m){console.log('FAIL  data.js: EGXD not found');process.exit(1)}
const EGXD=eval('('+m[1]+')');
const D=EGXD,dates=D.dates,px=D.px;
const evAll=(D.ce||[]).concat(D.pxadj||[]).filter(e=>e&&e.t&&e.d);
const evK=evAll.filter(e=>Number(e.k)>0);
const DAY=86400000,WIN=7;
const t=dt=>Date.parse(dt+'T00:00:00Z');
const near=(a,b)=>Math.abs(t(a)-t(b))<=WIN*DAY;

let fails=0,checks=0;
const fail=msg=>{fails++;console.log('FAIL  '+msg)};
const pass=()=>{checks++};
const info=[];

const tickers=Object.keys(px).filter(k=>px[k]&&Array.isArray(px[k].c));

/* يوم السوق: ≥4 أسهم هابطة ≥8% في نفس اليوم */
const breadth={};
for(const tk of tickers){const c=px[tk].c;let last=null;
  for(let i=0;i<c.length;i++){const b=c[i];if(!(b>0))continue;
    if(last!=null&&b/last-1<=-0.08)(breadth[dates[i]]=breadth[dates[i]]||[]).push(tk);
    last=b}}
const marketDay=d=>(breadth[d]||[]).length>=4;

/* A) هبوط مرجعي بلا حدث */
let dropCount=0;
for(const tk of tickers){
  const c=px[tk].c;let last=null,lastD=null;
  for(let i=0;i<c.length;i++){
    const b=c[i];if(!(b>0))continue;
    if(last!=null&&b/last-1<=-0.20){
      dropCount++;
      const pct=(b/last-1)*100;
      if(marketDay(dates[i])){info.push('يوم سوق: '+tk+' '+dates[i]+' '+pct.toFixed(1)+'%');}
      else if(evAll.some(e=>e.t===tk&&near(e.d,dates[i])))pass();
      else fail('هبوط مرجعي بلا حدث مسجّل: '+tk+' '+dates[i]+' '+last+'->'+b+' ('+pct.toFixed(1)+'%)');
    } else if(last!=null&&b/last-1<=-0.10&&!marketDay(dates[i])){
      info.push('هبوط كبير بلا حدث (مش مرجعي): '+tk+' '+dates[i]+' '+((b/last-1)*100).toFixed(1)+'%');
    }
    last=b;lastD=dates[i];
  }
}

/* B) حدث بمعامل بلا هبوط في الشريط — الهبوط المتوقع = 1 - 1/k، بسماحية 8 نقاط
   (حقوق الأصول بتدي هبوط صغير: ADIB k=1.1492 ⇒ -13%، مش -20%) */
for(const e of evK){
  const c=px[e.t]&&px[e.t].c;
  if(!c){fail('حدث على سهم بلا شريط: '+e.t+' '+e.d);continue}
  const want=-(1-1/Number(e.k))*100; // سالب
  let hit=false,last=null,obs=null;
  for(let i=0;i<c.length;i++){
    const b=c[i];if(!(b>0))continue;
    if(last!=null&&near(dates[i],e.d)){
      const d=(b/last-1)*100;
      if(obs==null||d<obs)obs=d;
      if(Math.abs(d-want)<=8){hit=true;break}
    }
    last=b;
  }
  if(hit)pass();
  else fail('حدث بمعامل بلا هبوط مطابق في الشريط (خطر مضاعفة): '+e.t+' '+e.d+' k='+e.k+' متوقع '+want.toFixed(1)+'% وطلع '+(obs==null?'—':obs.toFixed(1)+'%')+' — '+(e.txt||''));
}

if(info.length){console.log('— معلوماتي (مش فشل) —');info.forEach(x=>console.log('   '+x))}
console.log('\nأحداث بمعامل: '+evK.length+' · أحداث مسجّلة: '+evAll.length+' · هبوطات ≤-20%: '+dropCount);
console.log(checks+' ok, '+fails+' fail');
process.exit(fails?1:0);
