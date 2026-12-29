// 検索と、大辞典（big/）の表示。
//   assets/index.json … 例文・語源つきのページがある約1.5万語（活用形・カタカナからも引ける）
//   big/ja/<先頭の文字コード>.json … 日本語 → 英語
//   big/e/<頭3文字>.json … 約25万項目の見出しと訳。 big/p/<頭2文字>.json … その語を含む表現
(function(){
  var up=document.body.getAttribute('data-up')||'';
  var q=document.getElementById('q'),sug=document.getElementById('sug');
  var idx=null,by={},loading=null,cur=-1,hits=[],cache={},turn=0;
  function get(u){return cache[u]||(cache[u]=fetch(up+u).then(function(r){return r.ok?r.json():{}}).catch(function(){delete cache[u];return {}}))}
  function load(){
    if(idx)return Promise.resolve(idx);
    if(!loading)loading=fetch(up+'assets/index.json').then(function(r){return r.json()}).then(function(j){j.forEach(function(r){if(r.length>2)by[r[0]]=r});j.forEach(function(r){if(r.length<3){r[2]=(by[r[1]]||[])[2]||'';if(!by[r[0]])by[r[0]]=r}});idx=j;return j}).catch(function(){loading=null;return []});
    return loading;
  }
  function norm(t){return t.toLowerCase().replace(/[’]/g,"'").replace(/\s+/g,' ').trim()}
  function key(t,n){return (t+'___').slice(0,n).replace(/[^a-z0-9]/g,'_')}
  function shard(t){return get('big/e/'+key(t,3)+'.json')}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function bigUrl(k){return up+'word.html#'+encodeURIComponent(k)}
  function page(k){return Object.prototype.hasOwnProperty.call(by,k)?by[k]:null} // 例文つきのページ
  function url(k){var r=page(k);return r&&r[1]===k?up+'w/'+encodeURIComponent(k)+'.html':bigUrl(k)}

  var JA=/[^\x00-\x7f]/;
  function jaShard(t){return get('big/ja/'+t.charCodeAt(0).toString(16)+'.json')}
  function item(en,ja){var k=norm(en),r=page(k);return {label:en,k:k,s:r?r[2]:ja,u:url(k)}}
  // 日本語 → 英語。言葉がちょうど合うもの、次に前方一致
  function fromJa(t){return jaShard(t).then(function(d){
    var ex=(d[t]||[]).map(function(en){return item(en,t)}),more=[];
    if(ex.length<8)Object.keys(d).filter(function(k){return k!==t&&k.indexOf(t)===0}).sort(function(a,b){return a.length-b.length}).slice(0,8-ex.length)
      .forEach(function(k){var x=item(d[k][0],k);x.label=k+' → '+d[k][0];more.push(x)});
    return {ex:ex,more:more};
  })}
  // つづり間違い: 1字の違い・抜け・余分・隣どうしの入れ替わりを数える
  function dist(a,b,max){
    if(Math.abs(a.length-b.length)>max)return 9;
    var p2=[],p=[],c=[],i,j;for(j=0;j<=b.length;j++)p[j]=j;
    for(i=1;i<=a.length;i++){c=[i];var low=i;
      for(j=1;j<=b.length;j++){var x=a[i-1]===b[j-1]?0:1;c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+x);
        if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])c[j]=Math.min(c[j],p2[j-2]+1);if(c[j]<low)low=c[j]}
      if(low>max)return 9;p2=p;p=c}
    return p[b.length];
  }
  function typo(t){
    if(t.length<4||JA.test(t)||/ /.test(t))return [];
    var max=t.length<6?1:2,out=[];
    for(var i=0;i<idx.length;i++){var r=idx[i];if(JA.test(r[0]))continue;var d=dist(t,r[0],max);if(d<=max)out.push([d+(r[0][0]===t[0]?0:.6)+(r[0]===r[1]?0:.3)+i/idx.length,r])}
    out.sort(function(a,b){return a[0]-b[0]});var seen={};
    return out.filter(function(o){var k=o[1][1];if(seen[k])return false;seen[k]=1;return true}).slice(0,5).map(function(o){var r=o[1];return {label:'もしかして: '+r[0],k:r[0],guess:true,s:r[2],u:up+'w/'+encodeURIComponent(r[1])+'.html'}});
  }

  /* ---------- 候補 ---------- */
  function small(t){
    var pre=[],seen={},i,r;
    for(i=0;i<idx.length;i++)if(idx[i][0]===t)pre.push(idx[i]);
    for(i=0;i<idx.length&&pre.length<8;i++){r=idx[i];if(r[0]!==t&&r[0].indexOf(t)===0)pre.push(r)}
    return pre.filter(function(r){var k=r[0]+'>'+r[1];if(seen[k])return false;seen[k]=1;return true})
      .map(function(r){return{label:r[0]!==r[1]?r[0]+' → '+r[1]:r[0],k:r[0]===r[1]?r[0]:'',exact:r[0]===t,s:r[2],u:up+'w/'+encodeURIComponent(r[1])+'.html'}});
  }
  function search(t){
    var a=small(t);
    if(JA.test(t))return fromJa(t).then(function(j){
      var have={};return a.filter(function(x){return x.exact}).concat(j.ex,a.filter(function(x){return !x.exact}),j.more).filter(function(x){if(have[x.u])return false;have[x.u]=1;return true}).slice(0,12)});
    if(t.length<3)return Promise.resolve(a);
    return shard(t).then(function(d){
      var have={},b=[],ex=[];a.forEach(function(x){if(x.k)have[x.k]=1});
      Object.keys(d).forEach(function(k){if(k.indexOf(t)===0&&!have[k])(k===t?ex:b).push({label:d[k].h||k,k:k,s:d[k].s,u:url(k)})});
      b.sort(function(x,y){return x.k.length-y.k.length});
      var first=a.filter(function(x){return x.exact}),rest=a.filter(function(x){return !x.exact});
      var o=ex.concat(first,rest.slice(0,5),b).slice(0,12);return o.length?o:typo(t);
    });
  }
  function render(){
    if(!q.value.trim()){sug.hidden=true;return}
    sug.innerHTML=hits.length?hits.map(function(r,i){return '<li'+(i===cur?' class="on"':'')+'><a href="'+r.u+'"><b>'+esc(r.label)+'</b><span>'+esc(r.s)+'</span></a></li>'}).join(''):'<li class="none">見つかりませんでした</li>';
    favs(sug.parentNode);sug.hidden=false;
  }
  function update(){var n=++turn,t=norm(q.value);if(!t){hits=[];render();return}load().then(function(){return search(t)}).then(function(h){if(n===turn){hits=h;cur=-1;render()}})}

  /* ---------- 訳の表示 ---------- */
  var POS={'自':'自動詞','他':'他動詞','名':'名詞','C':'名詞','U':'名詞','動':'動詞','固':'固有名詞','冠':'冠詞','形':'形容詞','副':'副詞','前':'前置詞','接':'接続詞','代':'代名詞','助':'助動詞','間':'間投詞','略':'略語'};
  function mean(m){ // EJDict の記法を読みやすくする
    var ipa='';m=m.replace(/【([^】]*)】/,function(_,x){ipa=x;return ''});
    var last='',html=m.split(' / ').map(function(x){
      var p='';x=x.replace(/^(?:《(?:自|他|名|形|副|前|接|代|助|間|略|C|U|動|固|冠)》\s*)+/,function(a){p=POS[a[1]];return ''});
      x=esc(x.replace(/〈[CU]〉|^《[CU]》/g,'').replace(/《\+[^》]*》/g,'')).replace(/『([^』]*)』/g,'<b>$1</b>').replace(/《([^》]*)》/g,'<span class="n">［$1］</span>').trim();
      if(!x)return '';
      var h=(p&&p!==last?'<span class="tag">'+p+'</span> ':'')+x;if(p)last=p;return '<li>'+h+'</li>';
    }).join('');
    return {ipa:ipa,html:html};
  }
  function jList(j){return '<ul class="jl">'+j.map(function(x){return '<li><b>'+esc(x[0])+'</b>'+(x[1]?'<small>'+esc(x[1])+'</small>':'')+(x[2]?'<span class="n">（'+esc(x[2])+'）</span>':'')+'</li>'}).join('')+'</ul>'}
  function wList(w){return '<ul class="wn">'+w.map(function(x){return '<li><span class="tag">'+(POS[x[0]]||x[0])+'</span> '+esc(x[1].join('、'))+'<p class="def" lang="en">'+esc(x[2])+'</p></li>'}).join('')+'</ul>'}
  function phrases(k){
    if(/[ -]/.test(k))return Promise.resolve('');
    return get('big/p/'+key(k,2)+'.json').then(function(d){
      var p=d[k];if(!p)return '';
      var li=p.l.map(function(x){return '<li><a href="'+url(norm(x[0]))+'"><b>'+esc(x[0])+'</b><span>'+esc(x[1])+'</span></a></li>'}),n=30;
      return '<h2>'+esc(k)+' を含む表現（'+p.n+'）</h2><ul class="wl">'+li.slice(0,n).join('')+'</ul>'+
        (li.length>n?'<details class="more"><summary>続きを見る（あと'+(li.length-n)+'）</summary><ul class="wl">'+li.slice(n).join('')+'</ul></details>':'')+
        (p.n>li.length?'<p class="small">よく使われるものから'+li.length+'件を表示しています。</p>':'');
    });
  }
  // took care of → take care of のように、活用形を元に戻して引き直す
  function lemmas(t,irr){var a=t.split(' '),out=[];a.forEach(function(w,i){var r=page(w),m=irr[w]||(r&&r[1]);if(m&&m!==w){var b=a.slice();b[i]=m;out.push(b.join(' '))}});return out}
  function find(t){if(JA.test(t))return Promise.resolve(null);return shard(t).then(function(d){
    if(d[t])return [t,d[t]];
    return get('big/irr.json').then(function(irr){
      var l=lemmas(t,irr);
      return Promise.all(l.map(shard)).then(function(es){for(var i=0;i<l.length;i++)if(es[i][l[i]])return [l[i],es[i][l[i]]];return null});
    });
  })}
  function list(h){return '<ul class="wl">'+h.map(function(x){return '<li><a href="'+x.u+'"><b>'+esc(x.label)+'</b><span>'+esc(x.s)+'</span></a></li>'}).join('')+'</ul>'}
  function show(){
    var root=document.getElementById('big');if(!root)return;
    var t='';try{t=norm(decodeURIComponent(location.hash.slice(1)))}catch(e){}
    if(!t)return;
    load().then(function(){return find(t)}).then(function(r){
      if(!r&&JA.test(t))return fromJa(t).then(function(j){
        document.title=t+' を英語で | サクッと英和';
        root.innerHTML='<h1>'+esc(t)+'<small>を英語で</small></h1>'+(j.ex.length?list(j.ex):'<p>この言葉は見つかりませんでした。短い言葉に区切ると、見つかることがあります。</p>')+(j.more.length?'<h2>「'+esc(t)+'」で始まる言葉</h2>'+list(j.more):'');favs(root);
      });
      if(!r){
        document.title=t+' | サクッと英和';
        return search(t).then(function(h){return h.length?h:search(t.slice(0,Math.max(3,t.length-2)))}).then(function(h){root.innerHTML='<h1>'+esc(t)+'</h1><p>この見出しはありません。</p>'+(h.length?'<h2>近い見出し</h2>'+list(h):'');favs(root)});
      }
      var k=r[0],e=r[1],h=e.h||k,ms=(e.e||[]).map(mean),ipa=ms.map(function(m){return m.ipa}).filter(Boolean)[0];
      document.title=h+'の意味 | サクッと英和';
      return phrases(k).then(function(p){
        root.innerHTML='<h1>'+esc(h)+'</h1>'+(ipa?'<p class="meta"><span class="ipa">/'+esc(ipa)+'/</span></p>':'')+
          (ms.length?'<h2>意味</h2>'+ms.map(function(m){return '<ol class="senses">'+m.html+'</ol>'}).join(''):'')+
          (e.j?'<h2>'+(ms.length?'日本語での言い方':'意味')+'</h2>'+jList(e.j):'')+(e.w?'<h2>意味ごとの類語と英語の説明</h2>'+wList(e.w):'')+p;
        window.scrollTo(0,0);star(root,h,e.s||'');favs(root);voice(root,h);remember(h,bigUrl(k).replace(up,''));
      });
    });
  }
  // 例文つきのページ（w/*.html）に、大辞典の訳と表現を足す
  function extend(){
    var m=location.pathname.match(/\/w\/([^\/]+)\.html$/),art=document.querySelector('article.entry');if(!m||!art)return;
    var k=norm(decodeURIComponent(m[1]));star(art,k,art.dataset.g||'',art.dataset.y);voice(art,k);remember(k,'w/'+m[1]+'.html');
    load().then(function(){return Promise.all([shard(k),phrases(k)])}).then(function(r){
      var e=r[0][k]||{},box=document.createElement('div');
      box.innerHTML=(e.j?'<h2>日本語での言い方</h2>'+jList(e.j):'')+(e.w?'<details class="more"><summary>意味ごとの類語と英語の説明</summary>'+wList(e.w)+'</details>':'')+r[1];
      var near=[].filter.call(art.querySelectorAll('h2'),function(h){return /辞書順/.test(h.textContent)})[0];
      art.insertBefore(box,near||null);favs(box);
    });
  }

  /* ---------- 昼モード・夜モード（選ぶまでは昼モード） ---------- */
  (function(){var h=document.querySelector('.site-head .wrap'),r=document.documentElement;if(!h)return;
    var b=document.createElement('button');b.type='button';b.className='theme';
    function dark(){return r.dataset.theme==='dark'}
    function draw(){b.textContent=dark()?'昼モード':'夜モード';b.setAttribute('aria-label',b.textContent+'に切り替える')}
    b.onclick=function(){r.dataset.theme=dark()?'light':'dark';try{localStorage.setItem('eigo-theme',r.dataset.theme)}catch(e){}draw()};
    draw();h.appendChild(b)})();

  /* ---------- 音声（端末の読み上げ機能） ---------- */
  // Mac には Albert・Zarvox などの冗談用の声が英語として入っている。声の一覧が届く前に読ませると、それが選ばれてしまうので、
  // 一覧を待ってから、自然な声だけを順に探す。Mac 標準の Samantha は片言に聞こえるので Google の声を先にし、通信できないときだけ端末の声で読み直す。
  var GOOD=[/(premium|enhanced|natural|プレミアム|拡張)/i,/Google US English/,/^Samantha/,/^(Ava|Allison|Susan|Zoe|Evan|Nathan|Joelle|Tom|Alex)\b/,/Microsoft (Aria|Jenny|Guy|Zira|David|Mark)/,/^(Daniel|Karen|Moira|Tessa)/,/Google UK English/];
  function pick(vs){
    var en=vs.filter(function(v){return /^en[-_]/i.test(v.lang)}),us=en.filter(function(v){return /US/i.test(v.lang)});
    for(var i=0;i<GOOD.length;i++){var f=function(v){return GOOD[i].test(v.name)},x=us.filter(f)[0]||en.filter(f)[0];if(x)return x}
    return null;
  }
  function voices(cb){
    var s=speechSynthesis,v=s.getVoices(),done=false;if(v.length)return cb(v);
    function go(){if(done)return;done=true;cb(s.getVoices())}
    if(s.addEventListener)s.addEventListener('voiceschanged',go,{once:true});setTimeout(go,1500);
  }
  function say(t,local){voices(function(vs){
    if(local)vs=vs.filter(function(v){return v.localService});
    var s=speechSynthesis,u=new SpeechSynthesisUtterance(t),v=pick(vs);u.lang=v?v.lang.replace('_','-'):'en-US';u.rate=.92;if(v)u.voice=v;
    if(v&&v.localService===false&&!local)u.onerror=function(e){if(/network|synthesis|unavailable/.test(e.error))say(t,true)};
    if(s.speaking||s.pending)s.cancel();s.speak(u);
  })}
  function voice(root,w){
    if(!('speechSynthesis' in window))return;speechSynthesis.getVoices();
    function add(el,t,label){var b=document.createElement('button');b.type='button';b.className='say';b.setAttribute('aria-label',label);b.title=label;
      b.innerHTML='<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M4 9v6h4l5 4V5L8 9z"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/></svg>';
      b.onclick=function(){say(t)};el.appendChild(b)}
    var h=root.querySelector('h1');if(h&&w)add(h,w,w+' の発音を聞く');
    [].forEach.call(root.querySelectorAll('.ex .en'),function(p){add(p,p.textContent,'例文を聞く')});
  }

  (function(){var g=document.querySelector('article.guide');if(g)voice(g)})();

  /* ---------- お気に入り（☆）＝自分の単語帳（tango.html#my）。この端末に保存（合言葉を設定した端末だけ、/assets/marks.js がほかの端末とそろえる） ---------- */
  // 語 -> [語, 訳, 読み, 語の部品, 例文, 例文の訳, 分類]
  function book(){try{return JSON.parse(localStorage.getItem('eigo-tango'))||{}}catch(e){return {}}}
  function keep(k){try{localStorage.setItem('eigo-tango',JSON.stringify(k));return true}catch(e){return false}}
  function own(k,w){if(Object.prototype.hasOwnProperty.call(k,w))return w;var n=norm(w);return Object.keys(k).filter(function(x){return norm(x)===n})[0]} // 大文字・小文字の違いは同じ語とみなす
  function detail(root,w,g,y){
    var t=function(s){var e=root.querySelector(s);if(!e)return '';e=e.cloneNode(true);[].forEach.call(e.querySelectorAll('button'),function(b){b.remove()});return e.textContent.trim()};
    var pt=[].map.call(root.querySelectorAll('.etym.ja .part'),function(x){return x.querySelector('b').textContent+'（'+x.querySelector('small').textContent+'）'}).join('＋');
    return [w,g,y||'',pt,t('.ex .en'),t('.ex .ja'),''];
  }
  function toggle(w,rec){var k=book(),o=own(k,w);if(o!==undefined)delete k[o];else k[w]=rec;if(keep(k))paint();return own(book(),w)!==undefined}
  function paint(){
    var k=book(),have={},n=0;Object.keys(k).forEach(function(x){have[norm(x)]=1;n++});
    [].forEach.call(document.querySelectorAll('.fav,.star'),function(b){
      var on=!!have[norm(b.dataset.w)],l='「'+b.dataset.w+'」を'+(on?'お気に入りから外す':'お気に入りに入れる');b.setAttribute('aria-pressed',on);
      if(b.className==='star')b.textContent=on?'★ お気に入り（単語帳に入っています）':'☆ お気に入り（単語帳に入れる）';else{b.textContent=on?'★':'☆';b.title=l;b.setAttribute('aria-label',l)}
    });
    var m=document.getElementById('mybtn');if(m){m.hidden=!n;m.textContent='★ お気に入り '+n+'語を確認する'}
  }
  function star(root,w,g,y){
    var h=root.querySelector('h1');if(!h)return;var b=document.createElement('button');b.type='button';b.className='star';b.dataset.w=w;
    b.onclick=function(){toggle(w,detail(root,w,g,y))};h.insertAdjacentElement('afterend',b);paint();
  }
  // 検索の候補や語の一覧の、各行の右端に☆を付ける
  function favs(root){
    [].forEach.call(root.querySelectorAll('.sug li,.wl li'),function(li){
      var a=li.querySelector('a'),m=a&&a.getAttribute('href').match(/(?:^|\/)w\/([^\/#]+)\.html$|word\.html#(.+)$/);if(!m||li.querySelector('.fav'))return;
      var w=decodeURIComponent(m[1]||m[2]),x=a.querySelector('b'),l=x&&x.firstChild?x.firstChild.textContent.trim():'',g=a.querySelector('span');if(JA.test(w))return;
      var b=document.createElement('button');b.type='button';b.className='fav';b.dataset.w=norm(l)===norm(w)?l:w;b.dataset.g=g?g.textContent.trim():'';if(m[1])b.dataset.u=a.getAttribute('href');li.appendChild(b);
    });paint();
  }
  document.addEventListener('click',function(e){
    var b=e.target.closest&&e.target.closest('.fav');if(!b||!b.dataset.w)return;var w=b.dataset.w;
    if(!toggle(w,b.dataset.rec?JSON.parse(b.dataset.rec):[w,b.dataset.g||'','','','','','']))return;
    // 例文つきのページがある語は、訳・読み・例文も単語帳に写す
    if(b.dataset.u)fetch(b.dataset.u).then(function(r){if(!r.ok)throw 0;return r.text()}).then(function(h){
      var art=new DOMParser().parseFromString(h,'text/html').querySelector('article.entry'),k=book(),o=own(k,w);if(!art||o===undefined)return;
      k[o]=detail(art,o,art.dataset.g||k[o][1],art.dataset.y);keep(k)}).catch(function(){});
  });
  window.eigoFav={paint:paint};window.addEventListener('storage',function(e){if(e.key==='eigo-tango')paint();else if(e.key===null){paint();fill()}});window.addEventListener('pageshow',function(e){if(e.persisted)paint()});
  favs(document);
  // ほかの端末から届いたお気に入りは訳と読みだけなので、部品と例文を単語ページから写す（通信がないときは次に開いたときに写す）
  var filling=false;
  function fill(){
    var l;try{l=JSON.parse(localStorage.getItem('eigo-tango-fill'))}catch(e){}if(filling||!Array.isArray(l)||!l.length)return;filling=true;var w=l[0];
    fetch(up+'w/'+encodeURIComponent(w)+'.html').then(function(r){return r.ok?r.text():''}).then(function(h){
      var art=h&&new DOMParser().parseFromString(h,'text/html').querySelector('article.entry'),k=book(),c=k[w];
      if(art&&c&&!c[3]&&!c[4]){k[w]=detail(art,w,c[1],c[2]);keep(k)}
      var n=JSON.parse(localStorage.getItem('eigo-tango-fill'))||[];n=n.filter(function(x){return x!==w});n.length?localStorage.setItem('eigo-tango-fill',JSON.stringify(n)):localStorage.removeItem('eigo-tango-fill');filling=false;fill();
    }).catch(function(){filling=false});
  }
  fill();
  try{if(localStorage.getItem('marks-sync:v1')){var ms=document.createElement('script');ms.src='/assets/marks.js';document.head.appendChild(ms)}}catch(e){}

  /* ---------- 最近調べた単語（この端末だけに保存） ---------- */
  function recent(){try{return JSON.parse(localStorage.getItem('eigo-recent'))||[]}catch(e){return []}}
  function remember(w,u){try{localStorage.setItem('eigo-recent',JSON.stringify([[w,u]].concat(recent().filter(function(x){return x[0]!==w})).slice(0,24)))}catch(e){}}
  (function(){var s=document.getElementById('recent'),r=recent();if(!s||!r.length)return;
    s.querySelector('p').innerHTML=r.map(function(x){return '<a href="'+esc(up+x[1])+'">'+esc(x[0])+'</a>'}).join(' ');s.hidden=false})();
  // 404: 無い単語ページに来たときは、その語を大辞典で探せるようにする
  (function(){var n=document.getElementById('nf'),m=location.pathname.match(/\/w\/([^\/]+)\.html$/);if(!n||!m)return;
    var w='';try{w=decodeURIComponent(m[1])}catch(e){return}n.innerHTML='<p><a href="'+bigUrl(norm(w))+'"><b>'+esc(w)+'</b> を辞書で探す</a></p>'})();

  if(q){
    q.addEventListener('input',update);
    q.addEventListener('focus',function(){load()});
    q.addEventListener('keydown',function(e){
      if(e.isComposing)return;
      if(e.key==='ArrowDown'){e.preventDefault();cur=Math.min(cur+1,hits.length-1);render()}
      else if(e.key==='ArrowUp'){e.preventDefault();cur=Math.max(cur-1,0);render()}
      else if(e.key==='Enter'){
        var t=norm(q.value);if(!t)return;
        if(cur>=0){location.href=hits[cur].u;sug.hidden=true;return}
        load().then(function(){return search(t)}).then(function(h){
          var x=h.filter(function(r){return r.exact||(r.k===t&&!r.guess)})[0];
          location.href=x?x.u:bigUrl(t);sug.hidden=true;
        });
      }
      else if(e.key==='Escape'){sug.hidden=true}
    });
    document.addEventListener('click',function(e){if(!e.target.closest('.sform')||e.target.closest('.sug a'))sug.hidden=true});
    document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement!==q&&!/input|textarea/i.test(document.activeElement.tagName)){e.preventDefault();q.focus()}});
  }
  window.eigoSay=say;window.addEventListener('hashchange',show);show();extend();
})();
