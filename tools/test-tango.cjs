// 単語帳: 単語ページから入れる → 答えを開く → 覚えた / まだ → 記録が残る
const {chromium}=require('playwright'),A=require('assert');const B=process.argv[2]||'http://localhost:8001/eigo-tango/';
(async()=>{const b=await chromium.launch();try{const p=await b.newPage({viewport:{width:1000,height:900}}),err=[];p.on('pageerror',e=>err.push(e.message));
await p.goto(B+'w/tachycardia.html');await p.click('.star');A.match(await p.textContent('.star'),/入っています/);
await p.goto(B+'tango.html#my');await p.waitForSelector('.cards li');A.match(await p.textContent('.cards'),/tachycardia/);A(!(await p.isVisible('.cards .an')));
await p.click('.cards summary');A.match(await p.textContent('.cards details'),/頻脈[\s\S]*タキカーディア[\s\S]*tachy（速い）/);
await p.click('.ok button[data-v="0"]');await p.goto(B+'tango.html');await p.goto('about:blank');await p.goto(B+'tango.html#weak');await p.waitForSelector('.cards li');A.equal(await p.locator('.cards li').count(),1);
await p.click('.cards summary');await p.click('.ok button[data-v="1"]');A.equal(await p.locator('li.yes').count(),1);await p.goto('about:blank');await p.goto(B+'tango.html#my');await p.waitForSelector('text=今日の分は終わり');
await p.goto('about:blank');await p.goto(B+'tango.html#igaku/1');await p.waitForSelector('.cards li');A.equal(await p.locator('.cards li').count(),10);const w1=await p.textContent('.cards');
await p.click('#next');await p.waitForTimeout(200);A.notEqual(await p.textContent('.cards'),w1);await p.click('#rev');A(await p.locator('.cards li>b.ja').count()===10);await p.click('#rev');
// 検索の候補の☆ → 単語帳に訳と例文つきで入る → 一覧から外せる
const fk=()=>p.evaluate(()=>JSON.parse(localStorage.getItem('eigo-tango')||'{}'));
await p.goto(B+'index.html');await p.evaluate(()=>localStorage.removeItem('eigo-tango'));await p.reload();A(!(await p.isVisible('#mybtn')));
await p.fill('#q','novel');await p.waitForSelector('.sug .fav');const u0=p.url();await p.click('.sug .fav[data-w="novel"]');await p.waitForFunction(()=>/novel/.test((JSON.parse(localStorage.getItem('eigo-tango')).novel||[])[4]||''));
A.equal(p.url(),u0);A(await p.isVisible('.sug'));A.equal(await p.getAttribute('.sug .fav[data-w="novel"]','aria-pressed'),'true');A.match(await p.textContent('#mybtn'),/1語/);A((await fk()).novel[1]);
await p.goto(B+'word.html#take%20care%20of');await p.waitForSelector('.star');await p.click('.star');A((await fk())['take care of']);
await p.goto(B+'w/novel.html');A.match(await p.textContent('.star'),/入っています/);await p.waitForSelector('.wl .fav');await p.click('.wl .fav');A.equal(Object.keys(await fk()).length,3);
await p.goto(B+'list/rank-1.html');await p.click('.wl .fav');A.equal(Object.keys(await fk()).length,4);await p.click('.wl .fav');A.equal(Object.keys(await fk()).length,3);
await p.goto(B+'tango.html#eiken-2');await p.waitForSelector('.cards .fav');await p.click('.cards .fav');A.equal(Object.keys(await fk()).length,4);
await p.goto('about:blank');await p.goto(B+'tango.html#my');await p.waitForSelector('.cards li');A.equal(await p.locator('.cards li').count(),4);await p.click('.more summary');A.equal(await p.locator('.wl li').count(),4);
await p.click('.wl .fav[data-w="novel"]');A(!(await fk()).novel);A.equal(await p.getAttribute('.cards .fav[data-w="novel"]','aria-pressed'),'false');await p.click('.wl .fav[data-w="novel"]');A((await fk()).novel[4]);
for(const w of[375,1000]){await p.setViewportSize({width:w,height:800});for(const u of['tango.html','tango.html#igaku/2','list/igaku.html','list/rank-1.html','tango.html#my','w/hyperkalemia.html']){await p.goto('about:blank');await p.goto(B+u);await p.waitForTimeout(500);A(await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=0,u+w)}}
// スマホ: 1語ずつのカード。まだ → 同じセットの最後にもう一度 → 終わり
{const c=await b.newContext({viewport:{width:375,height:667},hasTouch:true,isMobile:true}),m=await c.newPage();m.on('pageerror',e=>err.push(e.message));
const state=()=>m.evaluate(()=>JSON.parse(localStorage.getItem('eigo-tango-state')||'{}')),word=()=>m.textContent('.card .q');
const fits=async()=>{const r=await m.evaluate(()=>({h:document.documentElement.scrollHeight-innerHeight,w:document.documentElement.scrollWidth-innerWidth,f:document.querySelector('.foot').getBoundingClientRect().bottom-innerHeight}));A(r.h<=1&&r.w<=0&&r.f<=1,JSON.stringify(r))};
await m.goto(B+'tango.html#eiken-p1');await m.waitForSelector('.card');await fits();const w0=await word();A(!(await m.isVisible('.ans')));await m.tap('.card .q');A(await m.isVisible('.ans'));A.match(await m.textContent('#yes'),/明日/);await fits();
await m.tap('#no');await m.waitForFunction(w=>document.querySelector('.card .q').textContent!==w,w0);A.equal((await state())[w0][2],1);
await m.tap('#undo');A.equal(await word(),w0);A(!(await state())[w0]);await m.tap('#see');await m.tap('#no');await m.waitForTimeout(250);
// 右へ払う
const w1=await word();await m.tap('#see');await m.evaluate(()=>{const e=document.querySelector('.card'),f=(t,x)=>e.dispatchEvent(new PointerEvent(t,{bubbles:true,pointerType:'touch',clientX:x,clientY:300}));f('pointerdown',100);f('pointermove',250);f('pointerup',250)});await m.waitForTimeout(250);A.equal((await state())[w1][0],1);
for(let i=0;i<8;i++){await m.tap('#see');await m.tap('#yes');await m.waitForTimeout(220)}
A.equal(await word(),w0);await m.tap('#see');await m.tap('#yes');await m.waitForSelector('text=このセットは終わりです');A.match(await m.textContent('.wl'),new RegExp(w0));A.equal((await state())[w0][2],0);await m.tap('#next');await m.waitForSelector('.card');
// 4択: 正解は次へ、不正解は「まだ」
await m.tap('[data-m=quiz]');await m.waitForSelector('.foot.four');await fits();A.equal(await m.locator('.foot button').count(),5);const q=await word();await m.tap('#dunno');A.equal(await m.locator('.right').count(),1);await fits();await m.tap('#go');A.equal((await state())[q][2],1);
const deck=await m.evaluate(()=>fetch('assets/deck/eiken-p1.json').then(r=>r.json())),q2=await word(),an=deck.find(x=>x[0]===q2)[1];await m.waitForSelector('.foot.four');await m.locator('.foot button',{hasText:an}).first().tap();await m.tap('#go');A.equal((await state())[q2][2],0);
// 記録の書き出しと読み込み
await m.goto(B+'tango.html');await m.waitForSelector('#out');await m.tap('#out');const t=await m.inputValue('#io textarea');await m.evaluate(()=>localStorage.clear());await m.goto('about:blank');await m.goto(B+'tango.html');await m.tap('#in');await m.fill('#io textarea','x');await m.tap('#go');A.match(await m.textContent('#msg'),/読み込めません/);await m.fill('#io textarea',t);await m.tap('#go');A.deepEqual(await state(),JSON.parse(t).state);A.equal((await state())[q][2],1);
// 復習・1語だけの単語帳・通信なし
await m.goto(B+'tango.html#due');await m.waitForSelector('.card');A.equal(await word(),q);
await m.evaluate(()=>navigator.serviceWorker.ready);await m.reload();await m.waitForSelector('.card');await c.setOffline(true);await m.goto('about:blank');await m.goto(B+'tango.html#toefl');await m.waitForSelector('.card,.foot');await c.close()}
A.deepEqual(err,[]);console.log('PASS tango')}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
