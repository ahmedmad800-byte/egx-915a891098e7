const V='134b',P='egx-real-beta-',C=P+V,ST=C+'-stg',FILES=['./','./index.html','./data.js?v='+V,'./manifest.json','./icon.png'];
self.addEventListener('install',e=>{e.waitUntil((async()=>{
 const rs=await Promise.all(FILES.map(u=>fetch(u,{cache:'reload'}).then(r=>{if(!r.ok)throw new Error('precache '+u+' '+r.status);return r})));
 await caches.delete(ST);const st=await caches.open(ST);
 for(let i=0;i<FILES.length;i++)await st.put(FILES[i],rs[i]);
 await caches.delete(C);const c=await caches.open(C);
 for(const rq of await st.keys())await c.put(rq,await st.match(rq));
 await caches.delete(ST);await self.skipWaiting()})())});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
 const k=await caches.keys();await Promise.all(k.filter(x=>x.indexOf(P)===0&&x!==C).map(x=>caches.delete(x)));await self.clients.claim()})())});
self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET'||new URL(q.url).origin!==location.origin)return;
 e.respondWith((async()=>{try{const r=await fetch(q);if(r&&r.ok){try{const c=await caches.open(C);c.put(q,r.clone())}catch(_){}return r}const c=await caches.match(q);return c||r}catch(_){const c=await caches.match(q);if(c)return c;if(q.mode==='navigate'){const i=await caches.match('./index.html');if(i)return i}throw _}})())});
