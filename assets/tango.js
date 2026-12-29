// 単語帳。10語で1セット。「覚えた」は間隔をあけて（1・3・7・14・30日後）、「まだ」はその日のうちにまた出す。
//   カード … 1語ずつ。答えを開いて、左右のスワイプかボタンで分ける（スマホの標準）
//   4択   … 意味を選ぶ。まちがえたら「まだ」になる
//   一覧   … 10語を並べ、答えは各語の下に隠す（PCの標準）
(function(){
  var root=document.getElementById('tango');if(!root)return;
  var decks=JSON.parse(document.getElementById('decks').textContent),GAP=[0,1,3,7,14,30],N=10,title=document.querySelector('h1');
  function load(k){try{return JSON.parse(localStorage.getItem(k))||{}}catch(e){return {}}}
  function save(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function today(){var d=new Date();return Math.floor((d.getTime()-d.getTimezoneOffset()*6e4)/864e5)}
  var st=load('eigo-tango-state'); // 語 -> [段階, 次に出す日, 直前に「まだ」か]
  var opt=load('eigo-tango-opt'),onkey=null;
  function $(s){return root.querySelector(s)}
  function mode(){return opt.mode||(window.matchMedia('(max-width:640px)').matches?'card':'list')}
  function setOpt(k,v){opt[k]=v;save('eigo-tango-opt',opt)}
  function get(k){return k==='my'?Promise.resolve(Object.values(load('eigo-tango'))):fetch('assets/deck/'+k+'.json').then(function(r){if(!r.ok)throw 0;return r.json()})}
  function all(){return Promise.all(['my'].concat(decks.map(function(d){return d[0]})).map(get)).then(function(a){var s={};a.forEach(function(l){l.forEach(function(c){if(!s[c[0]])s[c[0]]=c})});return Object.values(s)})}
  function shuffle(a){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),x=a[i];a[i]=a[j];a[j]=x}return a}
  function say(w){if(window.eigoSay)window.eigoSay(w)}
  function paint(){if(window.eigoFav)window.eigoFav.paint()}
  function isDue(w){var s=st[w];return s&&(s[1]<=today()||s[2])}

  /* ---------- 記録 ---------- */
  function level(w,ok,base){return ok?Math.min((base==null?(st[w]||[0])[0]:base)+1,GAP.length-1):0}
  // ほかのタブや、合言葉でそろえたほかの端末から届いた記録を読み直す
  function fresh(){try{var v=JSON.parse(localStorage.getItem('eigo-tango-state'));if(v&&typeof v==='object')st=v}catch(e){}}
  function mark(w,ok,base){fresh();var lv=level(w,ok,base);st[w]=[lv,today()+GAP[lv],ok?0:1];save('eigo-tango-state',st)}
  function after(w,ok){var d=GAP[level(w,ok)];return ok?(d===1?'明日':d+'日後'):'このあと'}

  /* ---------- 部品 ---------- */
  function star(c){return '<button type="button" class="fav" data-w="'+esc(c[0])+'" data-rec="'+esc(JSON.stringify(c))+'"></button>'} // 動きは search.js
  function sound(){return '<button type="button" class="say" aria-label="発音を聞く" title="発音を聞く">♪</button>'}
  function link(c,key){return (key==='my'?'word.html#'+encodeURIComponent(c[0]):'w/'+encodeURIComponent(c[0])+'.html')}
  function body(c){return (c[2]?'<p class="small">読み：'+esc(c[2])+'</p>':'')+(c[3]?'<p class="pt">'+esc(c[3])+'</p>':'')+(c[4]?'<p class="en">'+esc(c[4])+'</p><p class="ja">'+esc(c[5])+'</p>':'')}

  /* ---------- 単語帳の入口 ---------- */
  function full(on){document.body.classList.toggle('study',!!on);if(title)title.hidden=!!on;onkey=null}
  function home(){
    full(false);
    var my=Object.keys(load('eigo-tango')).length,ks=Object.keys(st),wk=ks.some(function(w){return st[w][2]}),du=ks.some(isDue);
    var ios=/iPhone|iPad|iPod/.test(navigator.userAgent),app=navigator.standalone||window.matchMedia('(display-mode:standalone)').matches;
    root.innerHTML=(du?'<p><a class="btn big" href="#due">今日の復習をはじめる</a></p>':'')+
      '<div class="dk"><a href="#my"><b>★ お気に入り</b><span>'+(my?my+'語':'検索の候補や単語ページの ☆ を押すと、ここに入ります')+'</span></a><a href="#weak"><b>まだ覚えていない語</b><span>'+(wk?'「まだ」にした語を見直す':'「まだ」にした語がここに集まります')+'</span></a></div>'+
      decks.map(function(d){return '<h2>'+esc(d[1])+'</h2><div class="dk"><a href="#'+d[0]+'"><b>すべて</b><span>'+d[2]+'語</span></a>'+d[3].map(function(c,i){return '<a href="#'+d[0]+'/'+i+'"><b>'+esc(c[0])+'</b><span>'+c[1]+'語</span></a>'}).join('')+'</div>'}).join('')+
      (app?'':'<h2>スマホでアプリとして使う</h2><p>'+(ios?'Safari の共有ボタンから「ホーム画面に追加」を選びます。':'スマホのブラウザでこのページを開き、iPhone は共有ボタン、Android はメニューから「ホーム画面に追加」を選びます。')+'全画面で開き、通信がなくても使えます。iPhone の記録はブラウザとは別になるので、追加した後はいつもアイコンから開いてください。</p>')+
      '<h2>記録をほかの端末へ移す</h2><p class="small">お気に入りと覚えた記録は、この端末の中にあります。<a href="/juken/sync/">合言葉でつないだとき</a>だけ、記録を預けてほかの端末とそろえます。書き出した文字をもう一方の端末で読み込んで、両方の記録を合わせることもできます。</p><p class="ok"><button type="button" id="out">書き出す</button><button type="button" id="in">読み込む</button></p><div id="io"></div>';
    $('#out').onclick=function(){
      var t=JSON.stringify({eigo:1,book:load('eigo-tango'),state:st});$('#io').innerHTML='<textarea readonly rows="4" aria-label="書き出した記録"></textarea><p class="small" id="msg">この文字をすべてコピーして、もう一方の端末へ送ってください。</p>';
      var a=$('#io textarea');a.value=t;a.select();if(navigator.clipboard)navigator.clipboard.writeText(t).then(function(){$('#msg').textContent='コピーしました。もう一方の端末で「読み込む」に貼り付けてください。'}).catch(function(){});
    };
    $('#in').onclick=function(){
      $('#io').innerHTML='<textarea rows="4" aria-label="読み込む記録" placeholder="書き出した文字を貼り付け"></textarea><p><button type="button" class="btn" id="go">この記録を合わせる</button></p><p class="small" id="msg"></p>';
      $('#go').onclick=function(){if(merge($('#io textarea').value)){home();$('#io').innerHTML='<p>記録を合わせました。</p>'}else $('#msg').textContent='読み込めませんでした。書き出した文字が最後まで入っているか確かめてください。'};
    };
  }
  function merge(t){
    var j;try{j=JSON.parse(t)}catch(e){return false}if(!j||j.eigo!==1||!j.book||!j.state)return false;
    var b=load('eigo-tango');Object.keys(j.book).forEach(function(w){var c=j.book[w];if(!b[w]&&Array.isArray(c)&&c.length===7&&c.every(function(x){return typeof x==='string'}))b[w]=c});
    Object.keys(j.state).forEach(function(w){var s=j.state[w];if(Array.isArray(s)&&s.length===3&&s.every(function(x){return typeof x==='number'&&isFinite(x)})&&s[0]>=0&&s[0]<GAP.length&&(!st[w]||s[1]>st[w][1]))st[w]=s});
    save('eigo-tango',b);save('eigo-tango-state',st);return true;
  }

  function open(h){
    var a=h.split('/'),d=decks.filter(function(x){return x[0]===a[0]})[0],name={my:'お気に入り',weak:'まだ覚えていない語',due:'今日の復習'}[a[0]]||(d?(a[1]&&d[3][a[1]]?d[3][a[1]][0]:d[1]):null),mix=a[0]==='weak'||a[0]==='due';
    if(!name){home();return}
    (mix?all():get(a[0])).then(function(l){
      if(a[0]==='weak')l=l.filter(function(c){return st[c[0]]&&st[c[0]][2]});
      if(a[0]==='due')l=l.filter(function(c){return isDue(c[0])});
      if(a[1]&&d&&d[3][a[1]])l=l.filter(function(c){return c[6]===d[3][a[1]][0]});
      page(name,l,a[0]);
    }).catch(function(){full(false);root.innerHTML='<p>読み込めませんでした。通信を確かめて、もう一度開いてください。</p><p><a href="#">単語帳へ戻る</a></p>'});
  }
  // 「まだ」だった語、復習日が来た語、新しい語の順
  function pick(l){
    function k(c){var s=st[c[0]];return !s?2:s[2]?0:1}
    return l.filter(function(c){return !st[c[0]]||isDue(c[0])}).sort(function(a,b){return k(a)-k(b)});
  }
  function tools(){
    var m=mode();return '<div class="modes"><span role="group" aria-label="確認のしかた">'+[['card','カード'],['quiz','4択'],['list','一覧']].map(function(x){return '<button type="button" data-m="'+x[0]+'" aria-pressed="'+(m===x[0])+'">'+x[1]+'</button>'}).join('')+'</span>'+
      '<button type="button" id="rev" aria-label="問題の向きを入れ替える">'+(opt.rev?'日→英':'英→日')+'</button>'+(m==='list'?'':'<button type="button" id="auto" aria-pressed="'+!!opt.auto+'">自動で発音</button>')+'</div>';
  }
  function bindTools(again){
    [].forEach.call(root.querySelectorAll('[data-m]'),function(b){b.onclick=function(){setOpt('mode',b.dataset.m);again()}});
    $('#rev').onclick=function(){setOpt('rev',!opt.rev);again()};
    var a=$('#auto');if(a)a.onclick=function(){setOpt('auto',!opt.auto);a.setAttribute('aria-pressed',!!opt.auto)};
  }
  function page(name,l,key){
    var due=pick(l);
    if(!due.length||mode()==='list'){full(false);list(name,l,key,due);return}
    study(name,l,key,due);
  }
  function mine(l,key){return key==='my'&&l.length?'<details class="more"><summary>お気に入りの一覧（'+l.length+'語）</summary><ul class="wl">'+l.slice().reverse().map(function(c){return '<li><a href="word.html#'+encodeURIComponent(c[0])+'"><b>'+esc(c[0])+'</b><span>'+esc(c[1])+'</span></a>'+star(c)+'</li>'}).join('')+'</ul></details>':''}

  /* ---------- カードと4択 ---------- */
  function study(name,l,key,due){
    var set=due.slice(0,N),queue=set.slice(),miss={},hist=[],done=0,pool=null,quiz=mode()==='quiz';
    full(true);
    function again(){page(name,l,key)}
    function bar(){return '<div class="sbar"><a href="#" aria-label="単語帳へ戻る">×</a><div class="prog" role="progressbar" aria-label="このセットの進み" aria-valuemin="0" aria-valuemax="'+set.length+'" aria-valuenow="'+done+'"><i style="width:'+done/set.length*100+'%"></i></div><button type="button" id="undo" aria-label="1つ前に戻す"'+(hist.length?'':' disabled')+'>↩</button></div>'}
    function answer(c,ok){
      hist.push({c:c,s:st[c[0]],m:miss[c[0]],d:done});mark(c[0],ok);queue.shift();
      if(ok)done++;else{miss[c[0]]=c;queue.push(c)} // 「まだ」は、このセットの最後にもう一度
      next();
    }
    function undo(){
      var h=hist.pop();if(!h)return;fresh();if(h.s)st[h.c[0]]=h.s;else delete st[h.c[0]];save('eigo-tango-state',st);
      if(!h.m)delete miss[h.c[0]];done=h.d;queue=[h.c].concat(queue.filter(function(x){return x!==h.c}));next();
    }
    function next(){
      if(!queue.length){end();return}
      var c=queue[0],rev=opt.rev,q=rev?c[1]:c[0];
      root.innerHTML=bar()+tools()+'<div class="card"><p class="q'+(rev?' ja':'')+'">'+esc(q)+'</p>'+(rev?'':'<p>'+sound()+star(c)+'</p>')+'<div class="ans" hidden>'+(rev?'<p class="an">'+esc(c[0])+' '+sound()+star(c)+'</p>':'<p class="an">'+esc(c[1])+'</p>')+body(c)+'<p><a href="'+esc(link(c,key))+'">くわしく見る</a></p></div></div><div class="foot"></div>';
      paint();bindTools(again);$('#undo').onclick=undo;window.scrollTo(0,0);
      [].forEach.call(root.querySelectorAll('.say'),function(b){b.onclick=function(e){e.stopPropagation();say(c[0])}});
      if(opt.auto&&!rev)say(c[0]);
      if(quiz)choices(c);else flip(c);
    }
    function reveal(c){$('.ans').hidden=false;$('.card').classList.add('open');if(opt.auto&&opt.rev)say(c[0])}
    function flip(c){
      var card=$('.card'),foot=$('.foot'),shown=false,x0=null,y0,dx=0;
      foot.innerHTML='<button type="button" class="btn" id="see">答えを見る</button>';
      function show(){if(shown)return;shown=true;reveal(c);
        foot.innerHTML='<button type="button" class="no" id="no"><b>まだ</b><small>'+after(c[0],false)+'</small></button><button type="button" class="yes" id="yes"><b>覚えた</b><small>'+after(c[0],true)+'</small></button>';
        $('#no').onclick=function(){go(false)};$('#yes').onclick=function(){go(true)}}
      function go(ok){card.style.transition='transform .16s,opacity .16s';card.style.transform='translateX('+(ok?60:-60)+'%)';card.style.opacity=0;onkey=null;foot.innerHTML='';setTimeout(function(){if(card.isConnected)answer(c,ok)},150)}
      $('#see').onclick=show;
      card.onclick=function(e){if(!e.target.closest('a,button'))show()};
      // 答えを開いた後は、右へ払うと「覚えた」、左へ払うと「まだ」
      card.addEventListener('pointerdown',function(e){if(shown&&e.pointerType!=='mouse'){x0=e.clientX;y0=e.clientY;dx=0}});
      card.addEventListener('pointermove',function(e){if(x0==null)return;dx=e.clientX-x0;if(Math.abs(dx)<Math.abs(e.clientY-y0))dx=0;card.style.transform=dx?'translateX('+dx+'px) rotate('+dx/40+'deg)':'';card.dataset.to=dx>70?'yes':dx<-70?'no':''});
      function up(){if(x0==null)return;x0=null;if(Math.abs(dx)>70)go(dx>0);else{card.style.transform='';card.dataset.to=''}}
      card.addEventListener('pointerup',up);card.addEventListener('pointercancel',function(){dx=0;up()});
      onkey=function(k){if(k===' '||k==='Enter')show();else if(shown&&k==='ArrowRight')go(true);else if(shown&&k==='ArrowLeft')go(false);else return false;return true};
    }
    function choices(c){
      var i=opt.rev?0:1,foot=$('.foot');
      (pool?Promise.resolve(pool):l.length>=40?Promise.resolve(l):all()).then(function(p){
        pool=p;if(queue[0]!==c||!foot.isConnected)return;
        // 訳の一部が重なる語は、どちらも正解に見えるので選択肢にしない
        function parts(s){return s.split(/[・、,，;；\/]/).map(function(x){return x.trim()}).filter(Boolean)}
        var mine=parts(c[1]),seen={},o=[c];seen[c[i]]=1;
        shuffle(p).some(function(x){if(!x[i]||x[0]===c[0]||seen[x[i]]||parts(x[1]).some(function(t){return mine.indexOf(t)>=0}))return false;seen[x[i]]=1;o.push(x);return o.length===4});
        o=shuffle(o);foot.className='foot four';foot.innerHTML=o.map(function(x){return '<button type="button">'+esc(x[i])+'</button>'}).join('')+'<button type="button" id="dunno">わからない</button>';
        var bs=[].slice.call(foot.querySelectorAll('button')),fin=false;
        function choose(n){if(fin||!bs[n])return;fin=true;var ok=o[n]===c;bs.forEach(function(b,k){b.disabled=true;if(o[k]===c)b.className='right';else if(k===n&&o[k])b.className='wrong'});reveal(c);
          var b=document.createElement('button');b.type='button';b.className='btn';b.id='go';b.textContent=ok?'次へ':'次へ（このあともう一度）';b.onclick=function(){answer(c,ok)};bs[4].replaceWith(b)}
        bs.forEach(function(b,n){b.onclick=function(){choose(n)}});
        onkey=function(k){if(/^[1-5]$/.test(k))choose(k-1);else if(fin&&(k===' '||k==='Enter'))$('#go').click();else return false;return true};
      }).catch(function(){foot.innerHTML='<p>選択肢を読み込めませんでした。「カード」に切り替えると続けられます。</p>'});
    }
    function end(){
      full(false);var m=Object.values(miss),rest=pick(l).length;
      root.innerHTML='<p class="crumb"><a href="#">単語帳</a> › '+esc(name)+'</p><h2>このセットは終わりです</h2>'+(m.length?'<p>もう一度見ておきたい語</p><ul class="wl">'+m.map(function(c){return '<li><a href="'+esc(link(c,key))+'"><b>'+esc(c[0])+'</b><span>'+esc(c[1])+'</span></a>'+star(c)+'</li>'}).join('')+'</ul>':'')+
        '<p class="fin">'+(rest?'<button type="button" class="btn" id="next">次の'+Math.min(N,rest)+'語へ</button> ':'')+'<a class="btn sub2" href="#">単語帳へ戻る</a></p>';
      paint();window.scrollTo(0,0);if(rest)$('#next').onclick=again;
    }
    next();
  }

  /* ---------- 一覧 ---------- */
  function list(name,l,key,due){
    var now=due.slice(0,N),rev=opt.rev;
    var h='<p class="crumb"><a href="#">単語帳</a> › '+esc(name)+'</p>'+tools();
    if(!l.length)h+=key==='my'?'<p>まだ語が入っていません。検索の候補や単語ページの ☆ を押すと、ここに入ります。</p>':'<p>いまは、ここに入っている語はありません。</p>';
    else if(!now.length)h+='<p>今日の分は終わりです。覚えた語は、日をあけてまた出ます。</p>';
    h+='<ol class="cards">'+now.map(function(c){
      var q=rev?'<b class="ja">'+esc(c[1])+'</b>':'<b>'+esc(c[0])+'</b>'+sound()+star(c);
      var a='<p class="an">'+(rev?esc(c[0])+star(c):esc(c[1]))+'</p>'+body(c)+'<p><a href="'+esc(link(c,key))+'">くわしく見る</a></p>';
      return '<li data-w="'+esc(c[0])+'">'+q+'<details><summary>答えを見る</summary>'+a+'<p class="ok"><button type="button" data-v="1">覚えた</button><button type="button" data-v="0">まだ</button></p></details></li>';
    }).join('')+'</ol>'+(due.length>N?'<p><button type="button" class="btn" id="next">次の'+Math.min(N,due.length-N)+'語へ</button></p>':now.length?'<p><button type="button" class="btn" id="next">もう一度まとめる</button></p>':'')+mine(l,key);
    root.innerHTML=h;paint();window.scrollTo(0,0);
    bindTools(function(){page(name,l,key)});
    var nx=$('#next');if(nx)nx.onclick=function(){
      // 答えを付けなかった語は、いちばん後ろへ回す
      var un=[].filter.call(root.querySelectorAll('.cards>li'),function(x){return !x.classList.contains('done')}).map(function(x){return x.dataset.w});
      l=l.filter(function(c){return un.indexOf(c[0])<0}).concat(l.filter(function(c){return un.indexOf(c[0])>=0}));page(name,l,key)};
    $('.cards').onclick=function(e){
      var li=e.target.closest('li'),b=e.target.closest('button');if(!li||!b)return;var w=li.dataset.w;
      if(b.classList.contains('fav'))return;if(b.classList.contains('say')){say(w);return}
      var ok=b.dataset.v==='1';if(!li.dataset.b)li.dataset.b=(st[w]||[0])[0];
      mark(w,ok,+li.dataset.b);
      li.className='done '+(ok?'yes':'no');[].forEach.call(li.querySelectorAll('.ok button'),function(x){x.setAttribute('aria-pressed',x===b)});
    };
  }

  document.addEventListener('keydown',function(e){if(!onkey||e.isComposing||e.metaKey||e.ctrlKey||e.altKey||/^(INPUT|TEXTAREA|A|BUTTON)$/.test(e.target.tagName))return;if(onkey(e.key))e.preventDefault()});
  function go(){var h='';try{h=decodeURIComponent(location.hash.slice(1))}catch(e){}if(h)open(h);else home()}
  window.addEventListener('hashchange',go);go();
  // 学習の途中の画面は動かさず、単語帳の入口だけを描き直す
  window.addEventListener('storage',function(e){if(e.key!==null&&e.key!=='eigo-tango-state'&&e.key!=='eigo-tango')return;fresh();if(!location.hash.slice(1)&&!root.querySelector('textarea'))home()});
  if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(function(){});
})();
