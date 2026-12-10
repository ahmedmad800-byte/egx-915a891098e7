/* الاختبار الدائم للبيانات المالية: مجموع 4 أرباع = السنة المنشورة، ومجموع 3 أرباع = 9 شهور المنشورة.
   بيكشف: العمود المكرر، عمود السنة الكاملة مسجل كربع، الربع المفقود، والطرح من عمود غلط.
   المقارنة بتتم على التراكمي المطبوع عند المصدر (cumulative_to_period) للأرباع من نفس السنة المالية. */
const fs=require('fs');
const P='/home/sandbox/egx/p/7720a1c09b6aea13dc735626/quarterly_all.json';
const Q=JSON.parse(fs.readFileSync(P,'utf8'));
const ITEMS=[['revenue','الإيراد'],['gross_profit','مجمل الربح'],['operating_profit','التشغيلي'],['net_income','صافي الربح']];
const tol=(x)=>Math.max(0.6,Math.abs(x)*0.005);
const out=[];let checked=0,skipped=0;
for(const t of Object.keys(Q)){
  const o=Q[t];
  if(o.series_invalid){out.push([t,'series_invalid','السلسلة معلّمة باطلة — مستبعدة']);continue}
  const ps=(o.periods||[]).filter(p=>p&&p.months===3&&p.period_end).slice().sort((a,b)=>a.period_end<b.period_end?-1:1);
  const fyEnd=o.fiscal_year_end_month||12;
  const fyOf=(p)=>{const y=+p.period_end.slice(0,4),m=+p.period_end.slice(5,7);return m<=fyEnd?y:y+1};
  const groups={};
  ps.forEach(p=>{const y=fyOf(p);(groups[y]=groups[y]||[]).push(p)});
  for(const y of Object.keys(groups)){
    const g=groups[y];
    if(g.length<2)continue;
    for(let k=0;k<g.length;k++){
      const p=g[k];
      const disc=(p.verify==='disclosure'||((p.key_items||{}).revenue||{}).source==='disclosure');
      if(disc||p.cum_unreliable){skipped++;continue}
      if(p.legacy_invalid){out.push([t,p.period_end+' ربع قديم','معلم باطل — مستبعد']);continue}
      const qn=k+1;
      for(const [key,lab] of ITEMS){
        const it=(p.key_items||{})[key];
        if(!it||typeof it.value!=='number')continue;
        const cum=it.cumulative_to_period;
        if(typeof cum!=='number'||cum<=0)continue;
        if(qn<2)continue;
        let sum=0,ok=true;
        for(let j=0;j<=k;j++){const v=((g[j].key_items||{})[key]||{}).value;if(typeof v!=='number'){ok=false;break}sum+=v}
        if(!ok)continue;
        checked++;
        const d=sum-cum;
        if(Math.abs(d)>tol(cum))out.push([t,'FY'+y+' Q1..Q'+qn+' '+lab,'مجموع الأرباع '+sum.toFixed(2)+' مقابل التراكمي المنشور '+cum.toFixed(2)+' (فرق '+d.toFixed(2)+')']);
      }
    }
  }
}

/* تنبيه مهم: الاختبار ده بيقيس اتساق المصدر مع نفسه، مش صحته.
   لو المصدر غلط بنفس الطريقة في الأرباع والتراكمي، الاختبار هيعدّي (زي مجمل ORWE 2025).
   عشان كده فيه جزء تاني: السنة لازم تطابق الرقم السنوي المطبوع في الإفصاح (quarter_gate.published_annual). */
const GATE=JSON.parse(fs.readFileSync('/home/sandbox/egx/p/7720a1c09b6aea13dc735626/quarter_gate.json','utf8'));
const PUB=(GATE&&GATE.published_annual)||{};
const need=[];
for(const t of Object.keys(Q)){
  const o=Q[t];if(o.series_invalid)continue;
  const ps=(o.periods||[]).filter(p=>p&&p.months===3&&p.period_end);
  const mub=ps.filter(p=>!(p.verify==='disclosure'||((p.key_items||{}).revenue||{}).source==='disclosure'));
  if(mub.length&&!PUB[t])need.push(t+' ('+mub.length+' ربع من مبرشر، مفيش سنوي مطبوع متحقق)');
}
console.log('\nسلاسل مبنية من مبرشر من غير تحقق من السنوي المطبوع: '+need.length);
need.forEach(x=>console.log('  - '+x));


/* الجزء التاني: السنة لازم تطابق الرقم السنوي المطبوع في الإفصاح، مش مجموع مبرشر.
   ده اللي كان هيمسك مجمل ORWE 2025 (مبرشر 3,485.32 مقابل المنشور 3,350.26). */
const ann=[];
Object.keys(PUB).forEach(t=>{
  if(t==='at')return;
  const o=Q[t];if(!o)return;
  const ps=(o.periods||[]).filter(p=>p&&p.months===3&&p.period_end);
  (PUB[t]||[]).forEach(fy=>{
    Object.keys(fy.items||{}).forEach(k=>{
      let sum=0,ok=true;
      ps.forEach(p=>{if(p.period_end>=fy.from&&p.period_end<=fy.to){const v=((p.key_items||{})[k]||{}).value;if(typeof v==='number')sum+=v;else ok=false}});
      if(!ok)return;
      const printed=fy.items[k];
      if(!printed)return;
      const d=sum-printed;
      /* التسامح المعلن: الأكبر من 0.1% من الرقم المطبوع أو 0.05 مليون. أي فرق فوقه FAIL. */
      const tolAnn=Math.max(0.05,Math.abs(printed)*0.001);
      if(Math.abs(d)>tolAnn)ann.push([t,fy.label+' '+k,'مجموع الأرباع '+sum.toFixed(2)+' مقابل السنوي المطبوع '+printed.toFixed(2)+' (فرق '+d.toFixed(2)+')']);
    });
  });
});
console.log('\nمقارنة بالسنوي المطبوع (أرقام الإفصاح): '+ann.length+' مخالفة');
ann.forEach(r=>console.log('  '+r[0]+' · '+r[1]+': '+r[2]));

const byT={};out.forEach(r=>{(byT[r[0]]=byT[r[0]]||[]).push(r)});
console.log('فحوص: '+checked+' · مستبعدة (صفوف إفصاح): '+skipped+' · أسهم فيها ملاحظات: '+Object.keys(byT).length);
Object.keys(byT).sort().forEach(t=>{console.log('== '+t);byT[t].forEach(r=>console.log('  '+r[1]+': '+r[2]))});
process.exit(0);
