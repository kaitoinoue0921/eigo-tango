// 単語帳。10語ずつ並べ、答えは各語の下に隠す。「覚えた」は間隔をあけて（1・3・7・14・30日後）、「まだ」はその日のうちにまた出す。
(function(){
  var root=document.getElementById('tango');if(!root)return;
  var decks=JSON.parse(document.getElementById('decks').textContent),GAP=[0,1,3,7,14,30],N=10;
  function load(k){try{return JSON.parse(localStorage.getItem(k))||{}}catch(e){return {}}}
  function save(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
  function esc(s){return String(s||'').replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function today(){var d=new Date();return Math.floor((d.getTime()-d.getTimezoneOffset()*6e4)/864e5)}
  var st=load('eigo-tango-state'); // 語 -> [段階, 次に出す日, 直前に「まだ」か]
  var opt=load('eigo-tango-opt');
  function get(k){return k==='my'?Promise.resolve(Object.values(load('eigo-tango'))):fetch('assets/deck/'+k+'.json').then(function(r){return r.json()})}
  function all(){return Promise.all(['my'].concat(decks.map(function(d){return d[0]})).map(get)).then(function(a){var s={};a.forEach(function(l){l.forEach(function(c){if(!s[c[0]])s[c[0]]=c})});return Object.values(s)})}
  function weakCount(){return Object.keys(st).filter(function(w){return st[w][2]}).length}
  function home(){
    var my=Object.keys(load('eigo-tango')).length,wk=weakCount();
    root.innerHTML='<div class="dk"><a href="#my"><b>自分の単語帳</b><span>'+(my?my+'語':'単語ページの「☆ 単語帳に入れる」で増やせます')+'</span></a><a href="#weak"><b>まだ覚えていない語</b><span>'+(wk?wk+'語':'「まだ」を押した語がここに集まります')+'</span></a></div>'+
      decks.map(function(d){return '<h2>'+esc(d[1])+'</h2><div class="dk"><a href="#'+d[0]+'"><b>すべて</b><span>'+d[2]+'語</span></a>'+d[3].map(function(c,i){return '<a href="#'+d[0]+'/'+i+'"><b>'+esc(c[0])+'</b><span>'+c[1]+'語</span></a>'}).join('')+'</div>'}).join('')+
      '<p class="small">記録は、このブラウザの中だけに保存されます。</p>';
  }
  function open(h){
    var a=h.split('/'),d=decks.filter(function(x){return x[0]===a[0]})[0],name=a[0]==='my'?'自分の単語帳':a[0]==='weak'?'まだ覚えていない語':d?(a[1]&&d[3][a[1]]?d[3][a[1]][0]:d[1]):null;
    if(!name){home();return}
    (a[0]==='weak'?all():get(a[0])).then(function(l){
      if(a[0]==='weak')l=l.filter(function(c){return st[c[0]]&&st[c[0]][2]});
      if(a[1]&&d)l=l.filter(function(c){return c[6]===d[3][a[1]][0]});
      page(name,l,a[0]);
    }).catch(function(){root.innerHTML='<p>読み込めませんでした。通信を確かめて、もう一度開いてください。</p>'});
  }
  function page(name,l,key){
    var t=today(),due=l.filter(function(c){var s=st[c[0]];return !s||s[1]<=t||s[2]});
    // 「まだ」だった語、復習日が来た語、新しい語の順
    due.sort(function(a,b){function k(c){var s=st[c[0]];return !s?2:s[2]?0:1}return k(a)-k(b)});
    var now=due.slice(0,N),rev=opt.rev;
    var h='<p class="crumb"><a href="#">単語帳</a> › '+esc(name)+'</p><p class="bar"><button type="button" class="theme" id="rev">'+(rev?'日本語 → 英語':'英語 → 日本語')+'（押すと入れ替え）</button></p>';
    if(!l.length)h+='<p>まだ語が入っていません。</p>';
    else if(!now.length)h+='<p>今日の分は終わりです。覚えた語は、日をあけてまた出ます。</p>';
    h+='<ol class="cards">'+now.map(function(c){
      var q=rev?'<b class="ja">'+esc(c[1])+'</b>':'<b>'+esc(c[0])+'</b>';
      var a=(rev?'<p class="an"><a href="w/'+encodeURIComponent(c[0])+'.html">'+esc(c[0])+'</a></p>':'<p class="an">'+esc(c[1])+'</p>')+(c[2]?'<p class="small">読み：'+esc(c[2])+'</p>':'')+(c[3]?'<p class="pt">'+esc(c[3])+'</p>':'')+
        (c[4]?'<p class="en">'+esc(c[4])+'</p><p class="ja">'+esc(c[5])+'</p>':'')+(rev?'':'<p><a href="word.html#'+encodeURIComponent(c[0])+'" data-w="'+esc(c[0])+'">くわしく見る</a></p>');
      return '<li data-w="'+esc(c[0])+'">'+q+(rev?'':'<button type="button" class="say" aria-label="発音を聞く" title="発音を聞く">♪</button>')+'<details><summary>答えを見る</summary>'+a+'<p class="ok"><button type="button" data-v="1">覚えた</button><button type="button" data-v="0">まだ</button></p></details></li>';
    }).join('')+'</ol>'+(due.length>N?'<p><button type="button" class="btn" id="next">次の'+Math.min(N,due.length-N)+'語へ</button></p>':now.length?'<p><button type="button" class="btn" id="next">もう一度まとめる</button></p>':'');
    root.innerHTML=h;window.scrollTo(0,0);
    [].forEach.call(root.querySelectorAll('a[data-w]'),function(x){if(key!=='my')x.href='w/'+encodeURIComponent(x.dataset.w)+'.html'});
    document.getElementById('rev').onclick=function(){opt.rev=!opt.rev;save('eigo-tango-opt',opt);page(name,l,key)};
    var nx=document.getElementById('next');if(nx)nx.onclick=function(){
      // 答えを付けなかった語は、いちばん後ろへ回す
      var shown=now.map(function(c){return c[0]}),un=shown.filter(function(w){return !root.querySelector('li[data-w="'+w+'"].done')});
      l=l.filter(function(c){return un.indexOf(c[0])<0}).concat(l.filter(function(c){return un.indexOf(c[0])>=0}));page(name,l,key)};
    root.querySelector('.cards').onclick=function(e){
      var li=e.target.closest('li'),b=e.target.closest('button');if(!li||!b)return;var w=li.dataset.w;
      if(b.className==='say'){if(window.eigoSay)window.eigoSay(w);return}
      var ok=b.dataset.v==='1',s=st[w]||[0,0,0],lv=ok?Math.min((li.dataset.b?+li.dataset.b:s[0])+1,GAP.length-1):0;
      if(!li.dataset.b)li.dataset.b=s[0];
      st[w]=[lv,today()+GAP[lv],ok?0:1];save('eigo-tango-state',st);
      li.className='done '+(ok?'yes':'no');[].forEach.call(li.querySelectorAll('.ok button'),function(x){x.setAttribute('aria-pressed',x===b)});
    };
  }
  function go(){var h=decodeURIComponent(location.hash.slice(1));if(h)open(h);else home()}
  window.addEventListener('hashchange',go);go();
})();
