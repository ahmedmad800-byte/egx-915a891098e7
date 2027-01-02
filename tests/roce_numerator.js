/* roce_numerator.js — ٢ يناير ٢٠٢٧
   حكم المجلس على بسط ROCE: ربح التشغيل **المطبوع**، وصف ١٤٧ ممنوع، ومفيش خلط مصادر.
   الاختبار ثابت (static): بيقرا `const ROCE3` من index.html ويتأكد من البسط لكل سنة.
   الفشل المعروف اللي لازم يمسك: 1,192.18 (صف ١٤٧) · أو رقم إيرادات بدل الربح · أو رقم من صف ١٣٦.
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
 const yrs=[];Object.keys(R).forEach(t=>{(R[t].yrs||[]).forEach(y=>yrs.push([t,y]))});
 ok('3 كل سنة معروضة ليها بسط أو سبب «بسط غير مقروء»',yrs.every(([t,y])=>y.ebit!=null||/بسط غير مقروء|مقام ناقص/.test(y.why||'')),yrs.filter(([t,y])=>y.ebit==null&&!/بسط|مقام/.test(y.why||'')).map(([t,y])=>t+':'+y.y));
 ok('4 مفيش 1,192.18 (صف ١٤٧) في أي بسط',yrs.every(([t,y])=>y.ebit!==1192.18),yrs.filter(([t,y])=>y.ebit===1192.18).map(([t,y])=>t+':'+y.y));
 const c=((R.CLHO||{}).yrs||[]).find(y=>y.y==='2024');
 ok('5 CLHO 2024 موجود',!!c);
 if(c){
  ok('6 CLHO 2024 البسط داخل ٠٫٥٪ من المطبوع 1,158.97',Math.abs(c.ebit-1158.97)/1158.97*100<=0.5,c.ebit);
  ok('7 CLHO 2024 البسط مش 1,192.18',c.ebit!==1192.18,c.ebit);
  ok('8 CLHO 2024 البسط مش الإيراد 5,420.40',c.ebit!==5420.40,c.ebit);
  ok('9 المعايرة مسجّلة على CLHO 2024',/معايرة/.test(c.calib||''),c.calib);
 }
 const e=((R.ETEL||{}).yrs||[]).find(y=>y.y==='2025');
 ok('10 ETEL 2025 بسطه المطبوع 28,768.67 مش صف ١٣٦ (29,553.64)',!e||Math.abs(e.ebit-28768.67)<0.01,e&&e.ebit);
 ok('11 كل نسبة محسوبة = البسط ÷ (أصول − التزامات)',yrs.every(([t,y])=>y.v==null||Math.abs(y.v-(y.ebit/y.ic*100))<0.02),yrs.filter(([t,y])=>y.v!=null&&Math.abs(y.v-(y.ebit/y.ic*100))>=0.02).map(([t,y])=>t+':'+y.y));
 ok('12 مفيش سنة بلا ربح مطبوع ومعروضة كرقم',yrs.every(([t,y])=>!(y.ebit==null&&y.v!=null)));
}
console.log('pass '+pass+' · fail '+fails);
process.exit(fails?1:0);
