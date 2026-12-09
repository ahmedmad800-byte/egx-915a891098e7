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
const byT={};out.forEach(r=>{(byT[r[0]]=byT[r[0]]||[]).push(r)});
console.log('فحوص: '+checked+' · مستبعدة (صفوف إفصاح): '+skipped+' · أسهم فيها ملاحظات: '+Object.keys(byT).length);
Object.keys(byT).sort().forEach(t=>{console.log('== '+t);byT[t].forEach(r=>console.log('  '+r[1]+': '+r[2]))});
process.exit(0);
