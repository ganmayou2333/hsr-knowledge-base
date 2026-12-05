// 零依赖标题、路径与正文摘要搜索（惰性索引 · ?q= 深链/返回恢复 · listbox 语义）。
// PR③：轻量索引（标题/路径/摘要）命中不足时，按类目懒加载全文分片并增量重算。
document.addEventListener('DOMContentLoaded', ()=>{
  const box = document.getElementById('search');
  const res = document.getElementById('results');
  const pc = document.getElementById('pagecount');
  const meta = document.getElementById('resultmeta');
  if(!box || !res || !window.TITLES) return;

  // 页面总数（数字由 JS 填入，不写死）
  if(pc) pc.textContent = String(window.TITLES.length);

  // 分类条目数：按 category 统计，填入 bento 卡片 .c
  const counts = {};
  window.TITLES.forEach(t=>{ counts[t.category]=(counts[t.category]||0)+1; });
  document.querySelectorAll('.cats .cat').forEach(a=>{
    const c = a.querySelector('.c');
    const key = a.getAttribute('data-cat');
    if(c && key && counts[key]) c.textContent = counts[key] + ' 页';
  });

  // prefers-reduced-motion：为真时不做平滑滚动
  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 归一化：小写 + 全角空格(\u3000)当普通空格
  const norm = s => String(s).toLowerCase().replace(/\u3000/g,' ');
  const esc = s => String(s).replace(/[&<>\"]/g, m=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[m]));

  // 惰性索引：载入只保留 titles.js 的原始数组引用，首次检索时才构建。
  let items = null;
  function index(){
    if(!items) items = window.TITLES.map(t=>({
      t, title: norm(t.title), path: norm(t.path), summary: norm(t.summary || '')
    }));
    return items;
  }

  // ---- 全文分片（PR③）：命中不足时才启动，按类目逐片加载 ----
  const manifest = window.SHARD_MANIFEST || null;
  const shards = (manifest && manifest.shards) || [];
  const FULL_MIN = 5;              // 轻量索引命中少于这个数才启动全文加载
  const FULL_MIN_LEN = 2;          // 关键词至少 2 个字符才启动全文加载：
                                   // 单字符（多为错别字）不该拉起 6.3 MB 全文索引
  let fullItems = null;
  let fullStarted = false;
  let fullDone = false;
  let fullFailed = 0;
  let fullLoaded = 0;
  let lastQuery = '';

  function fullIndex(){
    if(!fullItems) fullItems = [];
    return fullItems;
  }

  // 用 <script> 注入加载分片：file:// 下也能工作（不依赖 fetch）
  function loadShard(shard){
    return new Promise(resolve=>{
      const s = document.createElement('script');
      s.src = shard.file;
      s.onload = ()=>resolve(true);
      s.onerror = ()=>resolve(false);
      document.head.appendChild(s);
    });
  }

  async function loadAllShards(){
    for(let i=0;i<shards.length;i++){
      const ok = await loadShard(shards[i]);
      if(ok){
        const arr = (window.SHARDS||{})[shards[i].id] || [];
        const list = fullIndex();
        for(let j=0;j<arr.length;j++){
          const it = arr[j];
          list.push({
            t: { path: it.path, title: it.title, category: shards[i].category, summary: '' },
            title: norm(it.title), path: norm(it.path), summary: '', text: norm(it.text || '')
          });
        }
      } else {
        fullFailed++;
      }
      fullLoaded = i+1;
      // 每片到达后增量重算；重算必须保留键盘高亮（见 restoreSelection）
      if(lastQuery) render(lastQuery);
    }
    fullDone = true;
  }

  function startFull(){
    if(fullStarted || fullDone || !shards.length) return;
    fullStarted = true;
    loadAllShards();
  }

  let liNodes = [];
  let cur = -1; // 当前高亮项在 liNodes 中的索引

  // #resultmeta 承载所有非选项文案（计数 / 截断提示 / 空态）：
  // role="listbox" 的直接子元素只允许 role="option"
  function say(text){ if(meta) meta.textContent = text || ''; }

  function clear(){
    res.innerHTML = '';
    liNodes = [];
    cur = -1;
    box.setAttribute('aria-expanded','false');
    box.removeAttribute('aria-activedescendant');
  }

  // 键盘焦点保护：后台分片到达会触发重算，重算后必须把高亮恢复到同一个结果上，
  // 否则「↑↓ 选中 → Enter 打开」会被后台刷新打断（PR③ 的硬要求）。
  function currentHref(){
    if(cur < 0 || !liNodes[cur]) return null;
    const a = liNodes[cur].querySelector('a');
    return a ? a.getAttribute('href') : null;
  }
  function restoreSelection(href){
    if(!href) return;
    const idx = liNodes.findIndex(li=>{
      const a = li.querySelector('a');
      return a && a.getAttribute('href') === href;
    });
    if(idx < 0) return;
    cur = idx;
    liNodes[idx].setAttribute('aria-selected','true');
    liNodes[idx].classList.add('hl');
    box.setAttribute('aria-activedescendant', liNodes[idx].id);
  }
  function render(q){
    const keep = currentHref();      // 先记下当前高亮，重算后恢复
    clear();
    lastQuery = q;
    const nq = norm(q).trim();
    if(!nq) return;
    const light = index().filter(it=> it.title.includes(nq) || it.path.includes(nq) || it.summary.includes(nq));
    const deep = fullIndex().filter(it=> it.text.includes(nq));
    // 去重：同一页可能同时命中轻量与全文索引
    const seen = {};
    const matched = [];
    light.forEach(it=>{ if(!seen[it.t.path]){ seen[it.t.path]=1; matched.push(it); } });
    deep.forEach(it=>{ if(!seen[it.t.path]){ seen[it.t.path]=1; matched.push(it); } });
    matched.sort((a,b)=>{
      const rank = it => it.title === nq ? 0 : it.title.includes(nq) ? 1 : it.path.includes(nq) ? 2 : 3;
      return rank(a) - rank(b);
    });
    const hits = matched.slice(0,50);
    hits.forEach((h,i)=>{
      const li = document.createElement('li');
      li.id = 'res-'+i;
      li.setAttribute('role','option');
      li.setAttribute('aria-selected','false');
      const cat = h.t.category ? ' <span class="stat">'+esc(h.t.category)+'</span>' : '';
      const href = 'pages/' + h.t.path.split('/').map(encodeURIComponent).join('/');
      const summary = h.t.summary ? '<span class="result-summary">'+esc(h.t.summary)+'</span>' : '';
      li.innerHTML = `<a href="${href}">${esc(h.t.title)}</a>${cat}${summary}`;
      liNodes.push(li);
      res.appendChild(li);
    });
    if(liNodes.length) box.setAttribute('aria-expanded','true');
    restoreSelection(keep);
    // 状态行：计数 + 分片进度（PR③）。无结果时**始终**给出「没有匹配」，
    // 再补一句正在补全全文索引，避免用户以为搜索坏了。
    const shardInfo = fullStarted
      ? ' · 全文分片 ' + fullLoaded + '/' + shards.length + (fullFailed ? '（' + fullFailed + ' 片加载失败）' : '')
      : '';
    if(matched.length === 0){
      const canDeep = nq.length >= FULL_MIN_LEN;
      say('没有匹配「'+q+'」。试试：类别名（如 物品）、实体名（如 真珠）、或英文名（如 Pearl）。'
          + (fullStarted ? shardInfo : (canDeep ? ' · 正在补全全文索引…' : '')));
      if(!fullStarted && canDeep) startFull();
      return;
    }
    if(matched.length > 50){
      say('共 ' + matched.length + ' 条，显示前 50 条 · 还有 '+(matched.length-50)+' 条，请缩小关键词' + shardInfo);
    } else {
      say('找到 ' + matched.length + ' 条结果' + shardInfo);
    }
    // 命中不足 → 后台补全全文索引（PR③）。关键词过短时不启动，避免错别字拉起全量分片。
    if(matched.length < FULL_MIN && !fullStarted && nq.length >= FULL_MIN_LEN){
      startFull();
    }
  }
  // 键盘移动高亮：同步 aria-selected / aria-activedescendant，并保证可见
  function move(d){
    if(!liNodes.length) return;
    if(cur >= 0){
      liNodes[cur].setAttribute('aria-selected','false');
      liNodes[cur].classList.remove('hl');
    }
    cur = cur < 0 ? (d < 0 ? liNodes.length - 1 : 0) : (cur + d + liNodes.length) % liNodes.length;
    liNodes[cur].setAttribute('aria-selected','true');
    liNodes[cur].classList.add('hl');
    box.setAttribute('aria-activedescendant', liNodes[cur].id);
    liNodes[cur].scrollIntoView({block:'nearest', behavior: reduceMotion ? 'auto' : 'smooth'});
  }

  // ---- 深链 / 返回恢复：URL 带 ?q=关键词（兼容 #q=） ----
  function readQuery(){
    let q = '';
    try{
      const v = new URLSearchParams(window.location.search).get('q');
      if(v !== null){ q = v; }
      else {
        const h = window.location.hash || '';
        if(h.indexOf('#q=') === 0){
          const raw = h.slice(3);
          try{ q = decodeURIComponent(raw); }catch(e){ q = raw; }
        }
      }
    }catch(e){ q = ''; }
    return q || '';
  }
  function writeQuery(q){
    // 只替换当前历史条目（不新增记录），避免污染浏览器「返回」栈
    try{
      if(!window.history || !window.history.replaceState) return;
      window.history.replaceState(null, '', q ? ('?q=' + encodeURIComponent(q)) : window.location.pathname);
    }catch(e){ /* file:// 下部分浏览器禁止改写 URL：忽略，搜索本身不受影响 */ }
  }

  box.addEventListener('input', ()=>{ render(box.value); writeQuery(box.value); });
  box.addEventListener('keydown', e=>{
    // Let the input method handle candidate selection and confirmation.
    if(e.isComposing || e.keyCode === 229) return;
    if(e.key === 'ArrowDown'){ e.preventDefault(); move(1); }
    else if(e.key === 'ArrowUp'){ e.preventDefault(); move(-1); }
    else if(e.key === 'Enter'){
      e.preventDefault();
      if(cur >= 0 && liNodes[cur]){
        const a = liNodes[cur].querySelector('a');
        if(a) a.click();
      }
    }
    else if(e.key === 'Escape'){
      e.preventDefault();
      box.value = '';
      clear();
      writeQuery('');
      box.focus(); // 焦点留在输入框
    }
  });
  box.addEventListener('blur', ()=>{ box.setAttribute('aria-expanded','false'); });
  box.addEventListener('focus', ()=>{ if(liNodes.length) box.setAttribute('aria-expanded','true'); });

  // 载入即读深链（?q= 或 #q=）：填入搜索框并立即渲染结果（不刷新页面）
  const initialQ = readQuery();
  if(initialQ){ box.value = initialQ; render(initialQ); }

  // 浏览器「返回」：从 bfcache 恢复本页时 pageshow 触发，按 URL 的 ?q= 复原搜索词与结果
  window.addEventListener('pageshow', ()=>{
    const q = readQuery();
    if(q !== box.value){ box.value = q; render(q); }
  });
});
