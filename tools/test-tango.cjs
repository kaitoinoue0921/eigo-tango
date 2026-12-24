// 単語帳: 単語ページから入れる → 答えを開く → 覚えた / まだ → 記録が残る
const {chromium}=require('playwright'),A=require('assert');const B=process.argv[2]||'http://localhost:8001/eigo-tango/';
(async()=>{const b=await chromium.launch();try{const p=await b.newPage({viewport:{width:1000,height:900}}),err=[];p.on('pageerror',e=>err.push(e.message));
await p.goto(B+'w/tachycardia.html');await p.click('.star');A.match(await p.textContent('.star'),/入っています/);
await p.goto(B+'tango.html#my');await p.waitForSelector('.cards li');A.match(await p.textContent('.cards'),/tachycardia/);A(!(await p.isVisible('.cards .an')));
await p.click('.cards summary');A.match(await p.textContent('.cards details'),/頻脈[\s\S]*タキカーディア[\s\S]*tachy（速い）/);
await p.click('.ok button[data-v="0"]');await p.goto(B+'tango.html');await p.goto('about:blank');await p.goto(B+'tango.html#weak');await p.waitForSelector('.cards li');A.equal(await p.locator('.cards li').count(),1);
await p.click('.cards summary');await p.click('.ok button[data-v="1"]');A.equal(await p.locator('li.yes').count(),1);await p.goto('about:blank');await p.goto(B+'tango.html#my');await p.waitForSelector('text=今日の分は終わり');
await p.goto('about:blank');await p.goto(B+'tango.html#igaku/1');await p.waitForSelector('.cards li');A.equal(await p.locator('.cards li').count(),10);const w1=await p.textContent('.cards');
await p.click('#next');await p.waitForTimeout(200);A.notEqual(await p.textContent('.cards'),w1);await p.click('#rev');A(await p.locator('.cards li>b.ja').count()===10);
for(const w of[375,1000]){await p.setViewportSize({width:w,height:800});for(const u of['tango.html','tango.html#igaku/2','list/igaku.html','w/hyperkalemia.html']){await p.goto('about:blank');await p.goto(B+u);await p.waitForTimeout(500);A(await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0,u+w)}}
A.deepEqual(err,[]);console.log('PASS tango')}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
