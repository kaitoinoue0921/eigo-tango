// つづり間違い・日本語・品詞・音声・履歴の確認。リポジトリの親で python3 -m http.server 8001 を起動し、node tools/test-search.cjs
const {chromium}=require('playwright'),A=require('assert');const B=process.argv[2]||'http://localhost:8001/eigo-tango/';
(async()=>{const b=await chromium.launch();try{const p=await b.newPage({viewport:{width:1000,height:900}}),err=[];p.on('pageerror',e=>err.push(e.message));
await p.goto(B+'index.html');const type=async t=>{await p.fill('#q','');await p.fill('#q',t);await p.waitForTimeout(900);return p.textContent('#sug')};
A.match(await type('recieve'),/もしかして: receive/);A.match(await type('definately'),/もしかして: definitely/);A.match(await type('心不全'),/heart failure/);
A.match(await type('病変'),/^lesion/);A.match(await type('シャープ'),/sharp/);A.match(await type('sequelae'),/sequelae → sequela/);A.doesNotMatch(await type('sequela'),/sequelaed/);
await type('諦める');await p.keyboard.press('Enter');await p.waitForURL(/word\.html#/);await p.waitForSelector('#big .wl');A.match(await p.textContent('#big'),/give up/);
const pg=async w=>{await p.goto(B+'w/'+w+'.html');return p.textContent('article')};
A.match(await pg('i'),/代名詞\s*私は/);A.match(await pg('he'),/代名詞\s*彼は/);A.match(await pg('a'),/冠詞/);A.match(await pg('found'),/findの過去・過去分詞.*find（見つける）を見る/);
A.match(await pg('run'),/動詞[\s\S]*名詞/);A(await p.locator('h1 .say').count()===1&&await p.locator('.en .say').count()>2);A.match(await pg('seizure'),/ˈsiʒɚ/);
await p.goto(B+'index.html');A.match(await p.textContent('#recent'),/seizure/);
await p.emulateMedia({colorScheme:'dark'});await p.click('button.theme');const bg=()=>p.evaluate(()=>getComputedStyle(document.body).backgroundColor);A.equal(await bg(),'rgb(247, 247, 244)');await p.goto(B+'w/run.html');A.equal(await bg(),'rgb(247, 247, 244)');await p.click('button.theme');A.equal(await bg(),'rgb(22, 26, 24)');
const r=await p.goto(B+'404.html');A.match(await p.textContent('main'),/見つかりません/);await p.fill('#q','run');await p.waitForTimeout(900);A.match(await p.textContent('#sug'),/run/);
for(const w of[375,1000]){await p.setViewportSize({width:w,height:800});for(const u of['index.html','w/run.html','w/lesion.html','word.html#%E5%BF%83%E4%B8%8D%E5%85%A8']){await p.goto('about:blank');await p.goto(B+u);await p.waitForTimeout(900);A(await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0,u+w)}}
A.deepEqual(err,[]);console.log('PASS search')}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
