/* sw 239 — V239: تصميم صفحة فني الجديد كله (مواصفة أحمد 28/12، تنفيذ Muse 31/12): اتجاه EMA20/50/200، شارت بفترات وحجم وبيلز، دعم/مقاومة/وقف مستقل، هدفان وعائد/مخاطرة، نطاق 52 أسبوع ويومي، RSI/MACD/اتجاه حجم، تذبذب وبيتا وحجم، قوة نسبية EGX100 ونبض قطاع عام، أهداف محللين عدد ونطاق. عرض فقط، صفر تغيير قرار. */
/* sw 235 — V235: (i) الوقف بيقول «فوليوم من 35% لـ40% أو أكتر من متوسط 60 جلسة» — نص فقط، صفر تغيير في أي رقم أو قرار.
   sw 234 — V234: زيادة قصيرة في (i) الوقف — «· فوليوم ≥ 40% من متوسط 60 جلسة» — نص فقط، صفر تغيير في أي رقم أو قرار.
   sw 233 — V233: هامش الوقف حتمي من التاريخ (نافذة 40 جلسة) — اتشال أي حالة محفوظة، كل الأجهزة بتقرا نفس الرقم. نفس أرقام V232: ETEL 129.02 · EFID 18.10 · MTIE 6.23.
   sw 232 — V232: شرط فوليوم للوقف (دخول 0.40 · خروج 0.35) على الدرجات ١ و٢ و٣ — ETEL 142.26→129.02 · EFID 20.75→18.10 · MTIE 6.41→6.23 · والباقي زي ما هو · صفر تغيير قرار.
   sw 231 — V231: البوابة المالية 50 تدخل سلسلة القرار (dec + أولوية رسالة FO). صفر تغيير قرار على الـ34.
   sw 230 — V230: عبور لاند — قيمة عادلة جديدة 28.22 (مباشر تداول 31.10 + بايونيرز 32.54 بوزن 35%). صفر تغيير قرار على الـ34.
   sw 229 — V229: البوابة المالية 50 موصولة في سلسلة القرار (كانت معروضة بس). صفر تغيير قرار على الـ34.
   sw 228 — V228: إصلاح كسر — إرجاع الثابت AZ المحذوف (strongSupport/addZone كانوا بيرموا AZ is not defined لأي سهم مملوك). صفر تغيير في أي رقم.
   sw 227 — V227: نشر 31/12 — إلغاء +10% · سلم الهدف 3←2←1←القيمة العادلة · سلم الوقف خمس درجات · أوراسكوم على 207,445,294 مع تحذير بالاسم · الأوزان الخارجية 20/35 · البوابة المالية 50 · الميزان 30/40/10/20 · القيمة العادلة تحكم الحجم مش بوابة · نص الحجم معطّل · قيمة عادلة لأسهم بلا نموذج (BONY/FAIT/SAUD) · مكرر أوراسكوم 9.84 وصف 3Q2025 · بيتا v2 محجوبة (BETA2 off).
/* sw 226 — V226: أساس القيمة العادلة v1.4.5 — تكلفة حقوق ملكية لكل بنك بالبيتا (28.72/27.20/25.25%)، ترجيح هندسي للقيم الخارجية بوزن حسب نوع التقرير وعمره، OLFI مرجع بوزن صفر، وADIB 42.82 بـTERP على اكتتاب 10.10.
   sw 224 — V224: كارت حركة القطاعات: 3 صاعدة و3 هابطة من كل الـ18 قطاع، منسدلة تحت المربع بـ4 أسهم و«المزيد»، وكل القطاعات تحت الكارت، و214 لوجو حقيقي في logos/ (عرض بس، صفر تغيير في الأرقام).
   sw 210 — V210: كارت «سيولة السوق» بقى pro-rata من وقت البيانات (asof) وبأساس على نفس كون الفعلي.
   sw 172 — إصلاح تكلفة الترقية (قياس، مش تخمين):
   ١) FILES كان فيه './' و'./index.html' — نفس الملف بالبايت (نفس ETag و1,189,074 بايت) فكان بيتنزّل مرتين كل ترقية.
   ٢) كان بيحضّر './data.js?v='+V لكن الصفحة بتطلب data.js?v=36 — يعني 516,456 بايت بتتنزّل ومبتتقراش أبدًا.
   ٣) كل رد GET (منها ~5.5 ميجا JSON بيانات) كان بيتخزن في كاش النسخة، فكل ترقية بتمسحه ويتنزّل تاني.
      بقى ليه كاش بيانات مستقل مش بيتمسح مع النسخة. الترتيب لسه: الشبكة الأول (طزاجة البيانات زي ما هي).
   النتيجة المقاسة/المحسوبة لكل ترقية: توفير 1,189,074 + 516,456 = 1,705,530 بايت فك (≈665 ك.ب على السلك). */
const V='240',P='egx-real-',C=P+V,D='egxdata-1',FILES=['./index.html','./manifest.json','./icon.png'];
self.addEventListener('install',e=>{e.waitUntil((async()=>{
 const rs=await Promise.all(FILES.map(u=>fetch(u,{cache:'reload'}).then(r=>{if(!r.ok)throw new Error('precache '+u+' '+r.status);return r})));
 const c=await caches.open(C);
 for(let i=0;i<FILES.length;i++)await c.put(FILES[i],rs[i]);
 await self.skipWaiting()})())});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
 const k=await caches.keys();await Promise.all(k.filter(x=>x.indexOf(P)===0&&x!==C).map(x=>caches.delete(x)));await self.clients.claim()})())});
self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET'||new URL(q.url).origin!==location.origin)return;
 /* ملف مزامنة المحفظة مايتخزنش في الـsw: لازم يروح للشبكة على طول، عشان الفشل يبان فشل والمحلي يفضل زي ما هو. */
 if(q.url.indexOf('/portfolio.json')>=0)return;
 const fresh=/\/(prices|live|liq|opens)\.json/.test(q.url);
 const swr=!fresh&&q.url.indexOf('/p/')>=0&&q.url.indexOf('.json')>=0;
 if(swr){e.respondWith((async()=>{const c=await caches.open(D);const hit=await c.match(q);
   const net=fetch(q).then(r=>{if(r&&r.ok)c.put(q,r.clone());return r}).catch(()=>null);
   e.waitUntil(net);if(hit)return hit;const r=await net;if(r)return r;throw new Error('offline')})());return}
 e.respondWith((async()=>{try{const r=await fetch(q);if(r&&r.ok){try{const c=await caches.open(D);c.put(q,r.clone())}catch(_){}return r}
  const c=(await caches.match(q,{cacheName:D}))||(await caches.match(q));return c||r}catch(_){
  const c=(await caches.match(q,{cacheName:D}))||(await caches.match(q));if(c)return c;
  if(q.mode==='navigate'){const i=await caches.match('./index.html');if(i)return i}throw _}})())});
