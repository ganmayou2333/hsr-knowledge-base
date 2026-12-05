(function(){
  var KEY='hsr-theme';
  var ORDER=['system','light','dark'];
  function read(){ try{ var v=localStorage.getItem(KEY); return (v==='light'||v==='dark'||v==='system')?v:'system'; }catch(e){ return 'system'; } }
  function save(v){ try{ localStorage.setItem(KEY,v); }catch(e){} }
  function apply(v){
    var el=document.documentElement;
    if(v==='system'){ el.removeAttribute('data-theme'); } else { el.setAttribute('data-theme',v); }
  }
  function label(v){ return v==='system' ? '跟随系统' : (v==='dark' ? '暗色' : '亮色'); }
  var state=read(); apply(state);
  function paint(){
    var b=document.getElementById('theme-toggle'); if(!b) return;
    b.textContent=label(state);
    b.setAttribute('aria-label','当前主题：'+label(state)+'（点击切换）');
    b.setAttribute('title','当前主题：'+label(state)+'（依次切换：跟随系统 → 亮色 → 暗色）');
  }
  function toggle(){
    state=ORDER[(ORDER.indexOf(state)+1)%ORDER.length];
    apply(state); save(state); paint();
  }
  document.addEventListener('DOMContentLoaded',function(){
    var b=document.getElementById('theme-toggle');
    if(b) b.addEventListener('click',toggle);

    paint();
    // #14-1：--ui-topbar-h 以**实测**为准。CSS 里的 calc 只作首帧 / 无 JS 兜底，
    // 这里量 .topbar 的 offsetHeight 并内联覆盖 :root 变量（改字号、改 padding 都不会失配）。
    try{
      var root=document.documentElement;
      var bar=document.querySelector('.topbar');
      var syncTopbar=function(){
        var h=bar?bar.offsetHeight:0;
        if(h>0){ root.style.setProperty('--ui-topbar-h',h+'px'); }
      };
      syncTopbar();
      window.addEventListener('resize',syncTopbar,{passive:true});
      if(window.ResizeObserver && bar){ new ResizeObserver(syncTopbar).observe(bar); }
    }catch(e){ /* 老浏览器：保留 CSS 兜底值 */ }

    // 分类导航：默认收起（桌面与窄屏一致）——首屏留给正文，用户手动展开的选择按设备记住。
    // 无 JavaScript 时仍是可展开的 details（展开/收起都不依赖脚本）。
    // 窄屏（≤640px）强制收起：导航展开会独占整屏。
    try{
      var NAV_KEY='hsr-nav-open';
      var storedNav=null;
      try{ storedNav=localStorage.getItem(NAV_KEY); }catch(e){}
      var narrow=window.matchMedia && window.matchMedia('(max-width:640px)').matches;
      document.querySelectorAll('.sidenav details').forEach(function(d){
        if(storedNav==='1' && !narrow){ d.setAttribute('open',''); }
        else { d.removeAttribute('open'); }
        d.addEventListener('toggle',function(){
          try{ localStorage.setItem(NAV_KEY, d.open?'1':'0'); }catch(e){}
        });
      });
    }catch(e){ /* 老浏览器忽略 */ }
  });
})();
