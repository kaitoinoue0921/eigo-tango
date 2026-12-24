// 検索と、大辞典（big/）の表示。
//   assets/index.json … 例文・語源つきのページがある約1.5万語（活用形・カタカナからも引ける）
//   big/e/<頭3文字>.json … 約25万項目の見出しと訳。 big/p/<頭2文字>.json … その語を含む表現
(function(){
  var up=document.body.getAttribute('data-up')||'';
  var q=document.getElementById('q'),sug=document.getElementById('sug');
  var idx=null,loading=null,cur=-1,hits=[],cache={},turn=0;
  function get(u){return cache[u]||(cache[u]=fetch(up+u).then(function(r){return r.ok?r.json():{}}).catch(function(){delete cache[u];return {}}))}
  function load(){
    if(idx)return Promise.resolve(idx);
    if(!loading)loading=fetch(up+'assets/index.json').then(function(r){return r.json()}).then(function(j){idx=j;return j}).catch(function(){loading=null;return []});
    return loading;
  }
  function norm(t){return t.toLowerCase().replace(/[’]/g,"'").replace(/\s+/g,' ').trim()}
  function key(t,n){return (t+'___').slice(0,n).replace(/[^a-z0-9]/g,'_')}
  function shard(t){return get('big/e/'+key(t,3)+'.json')}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function bigUrl(k){return up+'word.html#'+encodeURIComponent(k)}
  function page(k){for(var i=0;i<idx.length;i++)if(idx[i][0]===k)return idx[i];return null} // 例文つきのページ
  function url(k){var r=page(k);return r&&r[1]===k?up+'w/'+encodeURIComponent(k)+'.html':bigUrl(k)}

  /* ---------- 候補 ---------- */
  function small(t){
    var pre=[],inc=[],seen={},i,r;
    for(i=0;i<idx.length;i++)if(idx[i][0]===t)pre.push(idx[i]);
    for(i=0;i<idx.length&&pre.length<8;i++){r=idx[i];if(r[0]!==t&&r[0].indexOf(t)===0)pre.push(r)}
    if(pre.length<8)for(i=0;i<idx.length&&pre.length+inc.length<8;i++){r=idx[i];if(/[^\x00-\x7f]/.test(t)&&(r[0].indexOf(t)>0||r[2].indexOf(t)>=0))inc.push(r)}
    return pre.concat(inc).filter(function(r){var k=r[0]+'>'+r[1];if(seen[k])return false;seen[k]=1;return true})
      .map(function(r){return{label:r[0]!==r[1]?r[0]+' → '+r[1]:r[0],k:r[0]===r[1]?r[0]:'',exact:r[0]===t,s:r[2],u:up+'w/'+encodeURIComponent(r[1])+'.html'}});
  }
  function search(t){
    var a=small(t);
    if(t.length<3||/[^\x00-\x7f]/.test(t))return Promise.resolve(a);
    return shard(t).then(function(d){
      var have={},b=[],ex=[];a.forEach(function(x){if(x.k)have[x.k]=1});
      Object.keys(d).forEach(function(k){if(k.indexOf(t)===0&&!have[k])(k===t?ex:b).push({label:d[k].h||k,k:k,s:d[k].s,u:url(k)})});
      b.sort(function(x,y){return x.k.length-y.k.length});
      var first=a.filter(function(x){return x.exact}),rest=a.filter(function(x){return !x.exact});
      return ex.concat(first,rest.slice(0,5),b).slice(0,12);
    });
  }
  function render(){
    if(!q.value.trim()){sug.hidden=true;return}
    sug.innerHTML=hits.length?hits.map(function(r,i){return '<li'+(i===cur?' class="on"':'')+'><a href="'+r.u+'"><b>'+esc(r.label)+'</b><span>'+esc(r.s)+'</span></a></li>'}).join(''):'<li class="none">見つかりませんでした</li>';
    sug.hidden=false;
  }
  function update(){var n=++turn,t=norm(q.value);if(!t){hits=[];render();return}load().then(function(){return search(t)}).then(function(h){if(n===turn){hits=h;cur=-1;render()}})}

  /* ---------- 訳の表示 ---------- */
  var POS={'自':'自動詞','他':'他動詞','名':'名詞','形':'形容詞','副':'副詞','前':'前置詞','接':'接続詞','代':'代名詞','助':'助動詞','間':'間投詞','略':'略語'};
  function mean(m){ // EJDict の記法を読みやすくする
    var ipa='';m=m.replace(/【([^】]*)】/,function(_,x){ipa=x;return ''});
    var last='',html=m.split(' / ').map(function(x){
      var p='';x=x.replace(/^《(自|他|名|形|副|前|接|代|助|間|略)》/,function(_,a){p=POS[a];return ''});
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
  function find(t){return shard(t).then(function(d){
    if(d[t])return [t,d[t]];
    return get('big/irr.json').then(function(irr){
      var l=lemmas(t,irr);
      return Promise.all(l.map(shard)).then(function(es){for(var i=0;i<l.length;i++)if(es[i][l[i]])return [l[i],es[i][l[i]]];return null});
    });
  })}
  function show(){
    var root=document.getElementById('big');if(!root)return;
    var t='';try{t=norm(decodeURIComponent(location.hash.slice(1)))}catch(e){}
    if(!t)return;
    load().then(function(){return find(t)}).then(function(r){
      if(!r){
        document.title=t+' | サクッと英和';
        return search(t.slice(0,Math.max(3,t.length-2))).then(function(h){root.innerHTML='<h1>'+esc(t)+'</h1><p>この見出しはありません。</p>'+(h.length?'<h2>近い見出し</h2><ul class="wl">'+h.map(function(x){return '<li><a href="'+x.u+'"><b>'+esc(x.label)+'</b><span>'+esc(x.s)+'</span></a></li>'}).join('')+'</ul>':'')});
      }
      var k=r[0],e=r[1],h=e.h||k,ms=(e.e||[]).map(mean),ipa=ms.map(function(m){return m.ipa}).filter(Boolean)[0];
      document.title=h+'の意味 | サクッと英和';
      return phrases(k).then(function(p){
        root.innerHTML='<h1>'+esc(h)+'</h1>'+(ipa?'<p class="meta"><span class="ipa">/'+esc(ipa)+'/</span></p>':'')+
          (ms.length?'<h2>意味</h2>'+ms.map(function(m){return '<ol class="senses">'+m.html+'</ol>'}).join(''):'')+
          (e.j?'<h2>'+(ms.length?'日本語での言い方':'意味')+'</h2>'+jList(e.j):'')+(e.w?'<h2>意味ごとの類語と英語の説明</h2>'+wList(e.w):'')+p;
        window.scrollTo(0,0);
      });
    });
  }
  // 例文つきのページ（w/*.html）に、大辞典の訳と表現を足す
  function extend(){
    var m=location.pathname.match(/\/w\/([^\/]+)\.html$/),art=document.querySelector('article.entry');if(!m||!art)return;
    var k=norm(decodeURIComponent(m[1]));
    load().then(function(){return Promise.all([shard(k),phrases(k)])}).then(function(r){
      var e=r[0][k]||{},box=document.createElement('div');
      box.innerHTML=(e.j?'<h2>日本語での言い方</h2>'+jList(e.j):'')+(e.w?'<details class="more"><summary>意味ごとの類語と英語の説明</summary>'+wList(e.w)+'</details>':'')+r[1];
      var near=[].filter.call(art.querySelectorAll('h2'),function(h){return /辞書順/.test(h.textContent)})[0];
      art.insertBefore(box,near||null);
    });
  }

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
          var x=h.filter(function(r){return r.k===t||r.exact})[0]||(/[^\x00-\x7f]/.test(t)?h[0]:null);
          location.href=x?x.u:bigUrl(t);sug.hidden=true;
        });
      }
      else if(e.key==='Escape'){sug.hidden=true}
    });
    document.addEventListener('click',function(e){if(!e.target.closest('.sform')||e.target.closest('.sug a'))sug.hidden=true});
    document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement!==q&&!/input|textarea/i.test(document.activeElement.tagName)){e.preventDefault();q.focus()}});
  }
  window.addEventListener('hashchange',show);show();extend();
})();
