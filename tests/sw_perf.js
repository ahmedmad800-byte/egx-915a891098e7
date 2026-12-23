/* sw_perf.js — اختبار ثابت لملف sw.js: تكلفة الترقية مالهاش تتضاعف.
   الفحص مبني على قياس 22/12/2026: './' و'./index.html' نفس الملف بالبايت (ETag 6b2a474b-1224d2،
   1,189,074 بايت)، وdata.js?v=171 بيتحضّر بينما الصفحة بتطلب data.js?v=36 (516,456 بايت ميتة)،
   وكل رد GET كان بيتخزن في كاش النسخة فيتمسح مع كل ترقية.
   Run from the repo root: node tests/sw_perf.js */
const fs=require('fs'),path=require('path');
const ROOT=process.env.ROOT||path.resolve(__dirname,'..');
const src=fs.readFileSync(path.join(ROOT,'sw.js'),'utf-8');
let pass=0,fails=0;
const ok=(n,c,g)=>{if(c)pass++;else{fails++;console.log('FAIL  '+n+(g===undefined?'':'   got: '+String(g).slice(0,300)))}};

const m=src.match(/const V='([^']+)',P='([^']+)',C=P\+V,D='([^']+)',FILES=\[([^\]]*)\]/);
ok('1 سطر الإعدادات موجود بصيغة V/P/C/D/FILES',!!m,m?null:src.slice(0,200));
const V=m&&m[1],P=m&&m[2],D=m&&m[3];
const FILES=m?m[4].split(',').map(s=>s.trim().replace(/^'|'$/g,'')).filter(Boolean):[];
ok('2 فيه ملفات precache',FILES.length>0,FILES);
ok('3 مفيش ملف مكرر بالمعنى (./ و ./index.html)',!(FILES.includes('./')&&FILES.includes('./index.html')),FILES);
ok('4 مفيش data.js بالـprecache (الصفحة بتطلبه بنسختها)',!FILES.some(f=>/data\.js/.test(f)),FILES);
ok('5 مفيش أي ملف precache بيستخدم نسخة الـsw في الكويري',!FILES.some(f=>f.indexOf('?v=')>=0||f.indexOf("'+V")>=0),FILES);
ok('6 index.html موجود في الـprecache (لازم لفتح أوفلاين)',FILES.indexOf('./index.html')>=0,FILES);
ok('7 كاش البيانات اسمه بره بادئة النسخة (مش بيتمسح مع الترقية)',!!D&&D.indexOf(P)!==0,{D,P});
ok('8 كاش البيانات ثابت الاسم (مش فيه V)',!!D&&D.indexOf(V)<0&&D.indexOf("'+"+ 'V')<0,D);
const act=src.match(/activate[\s\S]{0,400}/);
ok('9 الترقية بتمسح كاش النسخة القديمة بس',!!act&&/x\.indexOf\(P\)===0&&x!==C/.test(act[0]),act?act[0].slice(0,200):null);
ok('10 التخزين وقت التشغيل بيروح لكاش البيانات',/caches\.open\(D\)/.test(src)&&/caches\.match\(q,\{cacheName:D\}\)/.test(src),null);
ok('11 الشبكة الأول لسه (الطزاجة مالهاش تغيير)',/const r=await fetch\(q\)/.test(src)&&src.indexOf('cache-first')<0,null);
ok('12 fallback الفتح الأوفلاين لسه على index.html',/q\.mode==='navigate'[\s\S]{0,120}caches\.match\('\.\/index\.html'\)/.test(src),null);
ok('13 مفيش كاش وسيط (staging) بيكتب مرتين',!/ST=/.test(src)&&!/caches\.delete\(ST\)/.test(src),null);
ok('14 رقم النسخة رقم',/^\d+$/.test(String(V)),V);
console.log('----- '+pass+' ناجح، '+fails+' فاشل');
process.exit(fails?1:0);
