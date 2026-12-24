/* opmiss_reason.js — سبب المراجعة «الشرط الرابع مش مقروء» ليه نصه، مش النص العام (23 ديسمبر 2026).
   Run: node tests/opmiss_reason.js */
const fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const sw=fs.readFileSync(path.join(root,'sw.js'),'utf8');
let pass=0,fail=0;
const t=(n,c,g)=>{if(c)pass++;else{fail++;console.log('FAIL '+n+(g!==undefined?'  got: '+JSON.stringify(g):''))}};
const m=html.match(/\n if\(_v\.why==='opmiss'\)return Object\.assign\(base,\{([\s\S]{0,400}?)\}\);\n/);
t('1 فيه فرع صريح لسبب opmiss', !!m);
const body=m?m[1]:'';
t('2 نص الإجراء «مراجعة» مش «بيع»', /act:'مراجعة/.test(body), body.slice(0,80));
t('3 النص بيقول الشرط الرابع مش مقروء', /الشرط الرابع مش مقروء/.test(body));
t('4 مش بيستخدم النص العام «مفيش فترة مقارنة»', !/مفيش فترة مقارنة/.test(body));
t('5 النص العام بقى بعد فروع الأسباب (fallback) مش قبلها', html.indexOf("act:'مراجعة: مفيش فترة مقارنة'")>html.indexOf("_v.why==='opmiss'"));
t('6 _revReason فيها opmiss', /opmiss:'الشرط الرابع مش مقروء/.test(html));
t('7 نسخة الـsw = 181', /const V='181',/.test(sw), (sw.match(/const V='(\d+)'/)||[])[1]);
console.log('----- '+(pass+fail)+' إجمالي · '+pass+' ناجح · '+fail+' فاشل');
if(fail)process.exitCode=1;
