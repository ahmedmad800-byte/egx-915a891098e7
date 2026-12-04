const V='36',C='egx-real-'+V,FILES=['./','./index.html','./data.js?v='+V,'./manifest.json','./icon.png'];
self.addEventListener('install',e=>{e.waitUntil((async()=>{const c=await caches.open(C);for(const u of FILES){const r=await fetch(u,{cache:'reload'});if(!r.ok)throw new Error('precache '+u+' '+r.status);await c.put(u,r)}self.skipWaiting()})())});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{const k=await caches.keys();await Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)));await self.clients.claim()})())});
self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET'||new URL(q.url).origin!==location.origin)return;
 e.respondWith((async()=>{try{const r=await fetch(q);if(r&&r.ok){try{const c=await caches.open(C);c.put(q,r.clone())}catch(_){}return r}const c=await caches.match(q);return c||r}catch(_){const c=await caches.match(q);if(c)return c;if(q.mode==='navigate'){const i=await caches.match('./index.html');if(i)return i}throw _}})())});
