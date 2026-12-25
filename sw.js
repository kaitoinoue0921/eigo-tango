// 単語帳を、通信がないときも開けるようにする。つながっているときは、いつも新しいものを使う。
const C='eigo-tango-v1',BASE=new URL('./',self.location).pathname;
const SHELL=['tango.html','assets/style.css','assets/search.js','assets/tango.js','manifest.webmanifest',...['igaku','eiken-p1','eiken-2','toefl','juken'].map(d=>'assets/deck/'+d+'.json')];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('eigo-tango-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||!SHELL.includes(u.pathname.slice(BASE.length)))return;
  const key=BASE+u.pathname.slice(BASE.length);
  e.respondWith(fetch(e.request).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(key,k)))}return r}).catch(()=>caches.open(C).then(c=>c.match(key)).then(r=>r||Response.error())));
});
