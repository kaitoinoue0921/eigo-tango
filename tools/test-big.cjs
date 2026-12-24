// 大辞典の検索と表示。python3 -m http.server 8001 を起動して実行
const {chromium}=require('playwright'),A=require('assert');const B=process.argv[2]||'http://localhost:8001/';
(async()=>{const b=await chromium.launch();try{const p=await b.newPage({viewport:{width:1000,height:900}}),err=[];p.on('pageerror',e=>err.push(e.message));
const open=async h=>{await p.goto('about:blank');await p.goto(B+'word.html#'+encodeURIComponent(h));await p.waitForSelector('#big h1');return p.textContent('#big')};
A.match(await open('take care of'),/世話/);A.match(await open('Heart Failure'),/心不全/);A.match(await open('took care of'),/^take care of/);A.match(await open('deep vein thrombosis'),/深部静脈血栓症/);
A.match(await open('zzqqx'),/この見出しはありません/);A.match(await open('as'),/^as/);
await p.goto(B+'index.html');const type=async t=>{await p.fill('#q','');await p.fill('#q',t);await p.waitForTimeout(700)};
await type('myocardial inf');A.match(await p.textContent('#sug'),/心筋梗塞/);
await type('running');A.match(await p.textContent('#sug'),/run/);await type('心臓');A(await p.locator('#sug a').count());
await type('give up');await p.keyboard.press('Enter');await p.waitForURL(/word\.html#give%20up/);await p.waitForSelector('#big h1');
await p.goto(B+'index.html');await type('negotiate');await p.keyboard.press('Enter');await p.waitForURL(/w\/negotiate\.html/);await p.waitForSelector('text=日本語での言い方');
await p.goto(B+'w/break.html');await p.waitForSelector('text=break を含む表現');A(await p.locator('.wl a[href*="break%20down"]').count());
for(const w of[375,1000]){await p.setViewportSize({width:w,height:800});for(const u of['word.html#run','w/break.html','index.html']){await p.goto('about:blank');await p.goto(B+u);await p.waitForTimeout(900);A(await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0,u+w)}}
A.deepEqual(err,[]);console.log('PASS big')}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
