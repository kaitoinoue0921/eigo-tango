// Mac の声の一覧（冗談用の声が先頭、読み込みが遅れて届く）を再現し、自然な声が選ばれることを確かめる
const {chromium}=require('playwright'),A=require('assert');const B=process.argv[2]||'http://localhost:8001/eigo-tango/';
(async()=>{const b=await chromium.launch();try{for(const [names,want] of [[['Albert','Bad News','Fred','Google US English','Samantha','Zarvox'],'Samantha'],[['Albert','Google US English'],'Google US English'],[['Albert','Zarvox','Daniel'],'Daniel']]){
const p=await b.newPage();await p.addInitScript(names=>{let ready=false,cbs=[];window.__said=[];const vs=names.map(name=>({name,lang:name==='Daniel'?'en-GB':'en-US'}));
window.SpeechSynthesisUtterance=function(t){this.text=t};Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>ready?vs:[],addEventListener:(e,f)=>cbs.push(f),cancel(){},speak(u){window.__said.push([u.text,u.voice&&u.voice.name])}}});
window.__load=()=>{ready=true;cbs.forEach(f=>f())}},names);
await p.goto(B+'w/run.html');await p.click('h1 .say');A.deepEqual(await p.evaluate(()=>__said),[]);await p.evaluate(()=>__load());A.deepEqual(await p.evaluate(()=>__said),[['run',want]]);await p.close()}console.log('PASS voice')}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
