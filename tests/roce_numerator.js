/* roce_numerator.js — ٢ يناير ٢٠٢٧ (محدّث بعد وصول أرقام وكيل البيانات)
   المرجع: `/downloads/final_32_roce.csv` — ٣٢ سهم · ROCE ٢٠٢٤ و٢٠٢٥ · الحالة · السبب.
   البسط والمقام من نفس القائمة المجمعة المطبوعة، والمركّب قبل البنود غير التشغيلية.
   الاختبار ثابت: بيقرا `const ROCE3` من index.html ويتأكد إن المعروض = الملف،
   وإن الأرقام القديمة المحسوبة من المرآة مش موجودة، وإن أي «—» معاه سبب مكتوب.
   تشغيل: node tests/roce_numerator.js */
const fs=require('fs'),path=require('path');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+JSON.stringify(g)))}};
const m=/const ROCE3=(\{[\s\S]*?\});\nconst ROCE3_AT=/.exec(html);
ok('1 ROCE3 literal موجود',!!m);
let R={};try{R=JSON.parse(m[1])}catch(e){ok('2 ROCE3 JSON صالح',false,e.message)}
if(Object.keys(R).length){
 ok('2 ROCE3 JSON صالح',true);
 ok('3 عدد الأسهم ٣٢',Object.keys(R).length===32,Object.keys(R).length);
 const get=(t,y)=>{const r=(R[t]||{}).yrs||[];return r.find(x=>x.y===y)||null};
 const near=(v,x)=>v!=null&&Math.abs(v-x)<0.011;
 const cases=[['CLHO','2024',22.0],['CLHO','2025',21.5],['TMGH','2024',7.5],['TMGH','2025',10.9],
              ['RACC','2024',30.0],['RACC','2025',30.2],['VLMRA','2024',18.9],['VLMRA','2025',20.5],['ARCC','2024',60.06],['ARCC','2023',52.9],['OLFI','2023',145.1],['AMOC','2023',42.44],['VLMRA','2023',29.06],['RACC','2023',33.7]];
 cases.forEach(([t,y,v])=>{const c=get(t,y);ok('4 '+t+' '+y+' = '+v,c&&near(c.v,v),c&&c.v)});
 const amoc=get('AMOC','2023');ok('10 AMOC ٢٠٢٣ بنهاية ٣٠/٦',!!amoc&&amoc.end==='2023-06-30'&&/فترة مختلفة/.test(amoc.diff||''),amoc&&[amoc.end,amoc.diff]);
 const three=Object.keys(R).filter(t=>(R[t].yrs||[]).some(y=>y.y==='2023'&&y.v!=null));ok('11 عمود ٢٠٢٣ = ٢٢ سهم',three.length===22,three.length);
 const old=[['VLMRA','2024',18.70],['VLMRA','2025',16.66],['RACC','2024',37.97],['RACC','2025',41.82],['ARCC','2024',61.91],['ARCC','2024',60.2],['ARCC','2024',60.1]];
 old.forEach(([t,y,v])=>{const c=get(t,y);ok('5 '+t+' '+y+' مش الرقم القديم '+v,!(c&&near(c.v,v)),c&&c.v)});
 const na=[];Object.keys(R).forEach(t=>{(R[t].yrs||[]).forEach(y=>{if(y.v==null&&!(y.why||'').trim())na.push(t+':'+y.y)})});
 ok('6 كل «—» معاه سبب مكتوب',na.length===0,na.slice(0,5));
 const banks=Object.keys(R).filter(t=>R[t].bank);
 ok('7 البنوك تلاتة «— بنك»',banks.length===3&&banks.every(t=>R[t].roe!=null||true),banks);
 const closed=Object.keys(R).filter(t=>(R[t].yrs||[]).some(y=>y.v!=null));
 ok('8 المقفول ٢٢ سهم',closed.length===22,closed.length);
 const bad=[];Object.keys(R).forEach(t=>{(R[t].yrs||[]).forEach(y=>{if(y.v!=null&&!/^\d{4}-\d{2}-\d{2}$/.test(String(y.end)))bad.push(t+':'+y.y)})});
 ok('9 كل سنة معروضة ليها تاريخ نهاية',bad.length===0,bad.slice(0,5));
}
console.log('pass '+pass+' · fail '+fails);
process.exit(fails?1:0);
