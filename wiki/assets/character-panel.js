/* character-panel.js — 角色直达面板的**增量增强**（W-4.6-94 · +视图切换 / Lv.80 数值表排序）
 *
 * 静态优先：面板、筛选 chips、视图切换条、94 张卡片、Lv.80 数值表全部由 build_wiki.py 静态渲染
 * → 无 JS 时卡片视图照常可点可用（表格保持 hidden），本脚本之外的一切不依赖 JS。
 * 本脚本只做静态做不到的三件事：
 *   A. 筛选 —— 命途×属性×星级 叠加（AND 语义），**同一套判定**同时作用于 li.citem 与 tr.crow；
 *   B. 视图 —— 卡片 / 表格 两态切换，同步 hidden 与 aria-pressed；
 *   C. 排序 —— 点 th[data-sort="num"]，按 data-v 数值排序 tbody tr.crow（稳定 · 缺值恒沉底）。
 * 纪律：只切 hidden、只重排 tr.crow 的 DOM 顺序，**不改任何静态内容 / 不碰样式文件**；
 *       零依赖 · 不请求网络 · ES5（var / function / 无箭头函数 / 无模板串）。
 * 选择器全部防御性：本脚本只注入角色索引页，元素缺失即静默跳过，绝不抛错。
 */
(function () {
  "use strict";

  var root = document.getElementById("character-panel");
  if (!root) return;

  /* ---------------- 通用小工具（全部防御性） ---------------- */

  function toArray(list) {
    return Array.prototype.slice.call(list || []);
  }

  function attr(node, name) {
    if (!node || !node.getAttribute) return "";
    var v = node.getAttribute(name);
    return v == null ? "" : String(v);
  }

  /* 统一开关隐藏：hidden 属性是静态 HTML 与本脚本共享的唯一契约。
     needInline = true 的节点（ul.cgrid / table.ctable / tr.crow）可能被**作者样式**的 display
     盖掉 UA 的 [hidden]{display:none}（.cgrid 就是 display:grid；9 列表格也很可能为了横向滚动
     被写成 display:block），故额外补一个行内 display 兜底：隐藏时加、显示时清，绝不留残余内联样式。
     li.citem 不补：style.css 已有 `.citem[hidden]{display:none}`（见 style.css:389），
     而它是筛选热路径上节点最多的一类，只切属性最省。 */
  function setHidden(node, hide, needInline) {
    if (!node) return;
    if (hide) node.setAttribute("hidden", "hidden");
    else node.removeAttribute("hidden");
    if (!needInline) return;
    try {
      node.style.display = hide ? "none" : "";
    } catch (e) { /* 无 style 对象：hidden 属性已够用 */ }
  }

  function toggleClass(node, cls, on) {
    if (!node) return;
    try {
      if (node.classList) {
        if (on) node.classList.add(cls); else node.classList.remove(cls);
        return;
      }
    } catch (e) { /* 退回字符串兜底 */ }
    var cur = " " + String(node.className || "").replace(/\s+/g, " ") + " ";
    var has = cur.indexOf(" " + cls + " ") >= 0;
    if (on && !has) cur = cur + cls + " ";
    if (!on && has) cur = cur.split(" " + cls + " ").join(" ");
    node.className = cur.replace(/^\s+|\s+$/g, "");
  }

  /* ---------------- 节点（角色索引页的静态结构；任一缺失都不影响其余功能） ---------------- */

  var grid = root.querySelector("ul.cgrid");
  var items = grid ? toArray(grid.querySelectorAll("li.citem")) : [];

  var table = document.getElementById("cp-table") || root.querySelector("table.ctable");
  var tbody = table ? table.querySelector("tbody") : null;
  var rows = tbody ? toArray(tbody.querySelectorAll("tr.crow")) : [];
  var sortHeads = table ? toArray(table.querySelectorAll('th[data-sort="num"]')) : [];

  var viewBtns = toArray(root.querySelectorAll(".cp-view"));

  /* 只收集**筛选** chips：必须带 data-group。
     .cp-view 与 #cp-reset 同样是 button.chip 却没有 data-group，若混进这个集合，
     两套逻辑会争抢同一个 aria-pressed（点「表格」会顺带改写视图按钮的按下态），
     这里按 DOM 契约把它们排除。 */
  var chips = toArray(root.querySelectorAll("button.chip[data-group]"));
  var countEl = document.getElementById("cp-count");
  var reset = document.getElementById("cp-reset");

  /* 当前筛选状态：空串 = 该组不约束 */
  var sel = { path: "", element: "", rarity: "" };

  /* ---------- A. 筛选：一套判定，卡片与表格行共用 ----------
     li.citem 与 tr.crow 的 data-path / data-element / data-rarity 由构建脚本从同一份 items
     逐条写出（值逐字相同），所以判定只读属性名、不区分节点类型：逻辑复用，而非抄两份。 */
  function hit(node) {
    for (var g in sel) {
      if (sel[g] && attr(node, "data-" + g) !== sel[g]) return false;
    }
    return true;
  }

  function apply() {
    var i, ok, shown = 0;
    for (i = 0; i < items.length; i++) {
      ok = hit(items[i]);                       /* 卡片：li.citem */
      setHidden(items[i], !ok, false);
      if (ok) shown++;
    }
    for (i = 0; i < rows.length; i++) {
      setHidden(rows[i], !hit(rows[i]), true);  /* 表格行：同一个 hit() */
    }
    /* 计数只按角色数（.citem 可见数），表格行不重复计入 */
    if (countEl && items.length) {
      countEl.textContent = "显示 " + shown + " / " + items.length;
    }
  }

  chips.forEach(function (b) {
    b.addEventListener("click", function () {
      var g = attr(b, "data-group");
      var v = attr(b, "data-value");
      if (!g) return;
      sel[g] = v;
      chips.forEach(function (x) {
        if (attr(x, "data-group") === g) {
          x.setAttribute("aria-pressed", x === b ? "true" : "false");
        }
      });
      apply();
    });
  });

  if (reset) {
    reset.addEventListener("click", function () {
      sel = { path: "", element: "", rarity: "" };
      chips.forEach(function (b) {
        b.setAttribute("aria-pressed", attr(b, "data-value") === "" ? "true" : "false");
      });
      apply();
    });
  }

  /* ---------- B. 视图切换：卡片 / 表格（初始态 = 卡片，与静态 HTML 一致） ---------- */

  var VIEW_CARDS = "cards";
  var VIEW_TABLE = "table";
  var view = VIEW_CARDS;

  function renderView(next) {
    var want = next === VIEW_TABLE ? VIEW_TABLE : VIEW_CARDS;
    if (want === VIEW_TABLE && !table) want = VIEW_CARDS;   /* 没有表格：点按钮也不白屏 */
    view = want;
    var tableOn = view === VIEW_TABLE;
    setHidden(grid, tableOn, true);          /* 表格视图：收起卡片网格 */
    setHidden(table, !tableOn, true);        /* 卡片视图：收起表格（= 静态初态） */
    for (var i = 0; i < viewBtns.length; i++) {
      var on = attr(viewBtns[i], "data-view") === view;
      viewBtns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }

  viewBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      renderView(attr(b, "data-view"));
    });
  });

  /* ---------- C. 表头排序：tbody tr.crow 按 data-v 数值 ---------- */

  var sortCol = null;    /* 当前排序列的 th；null = 从未排过（保持服务端顺序） */
  var sortDesc = true;   /* 首次点击 = 降序 */

  /* 取某行某列的数值。data-v 是去掉千分位的纯数字串，空串 = 缺值（单元格显示 —）。
     返回 null 表示缺值；非数字 / 非有限值同样按缺值处理，不让 NaN 渗进比较函数。 */
  function numAt(row, col) {
    var cell = row && row.cells ? row.cells[col] : null;
    var raw = attr(cell, "data-v").replace(/[\s,]/g, "");
    if (!raw) return null;
    var n = Number(raw);
    return isFinite(n) ? n : null;
  }

  function colOf(th) {
    var ci = th.cellIndex;
    if (typeof ci === "number" && ci >= 0) return ci;
    var sibs = th.parentNode ? toArray(th.parentNode.children) : [];
    for (var i = 0; i < sibs.length; i++) if (sibs[i] === th) return i;
    return -1;
  }

  function orderBy(th, desc) {
    if (!tbody) return;
    var col = colOf(th);
    if (col < 0) return;

    /* 稳定排序：把「排序前的 DOM 相对顺序」记为下标 i，值相等时按下标比较 →
       相同值保持原相对顺序。基准每次排序都重新采样，所以反复点同一列只会反转数值序，
       不会把等值行越洗越乱。 */
    var snapshot = toArray(tbody.querySelectorAll("tr.crow"));
    if (!snapshot.length) return;
    var decor = [];
    for (var i = 0; i < snapshot.length; i++) {
      decor.push({ node: snapshot[i], v: numAt(snapshot[i], col), i: i });
    }

    decor.sort(function (a, b) {
      var an = a.v === null, bn = b.v === null;
      /* 缺值恒沉底且与升降序无关；两者都缺 → 保持原相对顺序 */
      if (an || bn) return an && bn ? (a.i - b.i) : (an ? 1 : -1);
      if (a.v !== b.v) return desc ? (b.v - a.v) : (a.v - b.v);
      return a.i - b.i;                 /* 等值：稳定 tiebreak */
    });

    /* 一次性落盘：fragment 里已按目标顺序排好，append 只移动 tr.crow（被筛掉的行一并带上），
       tbody 里若还有非 .crow 节点则原位不动。 */
    var frag = document.createDocumentFragment();
    for (var k = 0; k < decor.length; k++) frag.appendChild(decor[k].node);
    tbody.appendChild(frag);
  }

  function paintSort(th, desc) {
    for (var i = 0; i < sortHeads.length; i++) {
      var h = sortHeads[i];
      var on = h === th;
      h.setAttribute("aria-sort", on ? (desc ? "descending" : "ascending") : "none");
      toggleClass(h, "is-sorted", on);
    }
  }

  sortHeads.forEach(function (th) {
    th.addEventListener("click", function () {
      var again = th === sortCol;
      var desc = again ? !sortDesc : true;   /* 同列再点 → 反转；新列首次 → 降序 */
      sortCol = th;
      sortDesc = desc;
      orderBy(th, desc);
      paintSort(th, desc);
    });
  });

  /* ---------------- 初始态：卡片视图（与静态 HTML 完全对齐）+ 全量显示 ---------------- */
  renderView(VIEW_CARDS);
  apply();
})();

/* ===================================================================
 * hero 过场动画（R2，方案 α-2：并入本脚本 —— 零新请求、零竞态、零 HTML 改动）
 * -------------------------------------------------------------------
 * 流程：首次点击某角色卡 → 插入 .hero-overlay 播 840ms 过场 → 跳转详情页。
 * 铁律：
 *   1. e.preventDefault() 只能在 overlay **插入成功之后**调用；
 *      任何异常路径都直接 return，放行浏览器原生跳转（最坏 = 回到没有动画的今天）。
 *   2. 只新增运行时节点（overlay），不改动任何静态内容、不重排网格、不加静态类名。
 *   3. 零依赖、零外链、零新请求；256px 立绘**点播时**才创建 img 元素；
 *      无立绘角色（缺 avatar 图标的那 4 个）直接走 SVG 剪影，连请求都不发，因此不会出现坏图。
 *   4. 每会话每角色只播一次（sessionStorage 键 hsr-hero-v1）；
 *      存储不可用 / prefers-reduced-motion:reduce → 不播、不记账，直接原生跳转。
 *   5. 无障碍：overlay aria-hidden，不移动焦点、不加 role=dialog、内部无 tabindex；
 *      Esc 与点击 overlay 都是「跳过并继续跳转」；键盘 Enter 与鼠标走同一条路径。
 * =================================================================== */
(function () {
  "use strict";

  var panel = document.getElementById("character-panel");
  if (!panel) return;

  var STORE = "hsr-hero-v1";
  var DEFAULT_MS = 840;      /* 与 style.css 的 --hero-total 默认值一致；运行时以 CSS 为准 */
  var nav = false;           /* navigateOnce 幂等标志 */
  var overlay = null;        /* 当前过场层；null = 没有 */
  var pendingHref = "";
  var timers = [];

  function reduceMotion() {
    try {
      if (!window.matchMedia) return false;
      var m = window.matchMedia("(prefers-reduced-motion: reduce)");
      return !!(m && m.matches);
    } catch (e) {
      return false;
    }
  }

  /* 读：返回数组 = 已播过的 id；返回 null = 存储不可用（保守视为「已看过」） */
  function readStore() {
    try {
      var raw = window.sessionStorage.getItem(STORE);
      if (!raw) return [];
      var a = JSON.parse(raw);
      if (!a || typeof a.length !== "number") return null;
      var out = [];
      for (var i = 0; i < a.length; i++) out.push(String(a[i]));
      return out;
    } catch (e) {
      return null;
    }
  }

  function writeStore(id) {
    try {
      var a = readStore();
      if (!a) return;
      if (a.length > 300) a = [];   /* 防脏数据撑爆；94 个角色远达不到 */
      if (a.indexOf(id) < 0) a.push(id);
      window.sessionStorage.setItem(STORE, JSON.stringify(a));
    } catch (e) { /* 隐私模式：静默忽略 */ }
  }

  /* 总时长以 CSS 变量 --hero-total 为唯一真相源。
     #14-7：同时接受 "840ms" 与 "0.84s"（原实现只 parseFloat，写 s 单位会静默退回默认值）。 */
  function heroTotal() {
    try {
      var raw = String(window.getComputedStyle(document.documentElement)
        .getPropertyValue("--hero-total")).trim();
      var m = /^([\d.]+)\s*(ms|s)?$/i.exec(raw);
      if (m) {
        var n = parseFloat(m[1]);
        if (isFinite(n) && n > 0) {
          return /^s$/i.test(m[2] || "") ? n * 1000 : n;
        }
      }
    } catch (e) { /* 忽略 */ }
    return DEFAULT_MS;
  }

  /* 首帧（背板 + 擦除）时长 = --hero-total 的 1/7（CSS 里 21 步中的 3 步，默认 120ms）。
     与 CSS 同源：改 --hero-total 一个变量，data-state 的 enter→hero 切换点也跟着缩放。
     #14-6 耦合点（改一处必须同步的四处，均为 `步数/21`）：
       · 本函数 → 1/7 = 3/21，决定 data-state 切到 hero 的时刻；
       · style.css `.hero-frame` / `.hero-br-*` / `.hero-spine` 的 duration = `--hero-stagger * 3~6`；
       · style.css `.hero-hint` delay = `--hero-stagger * 3`（#14-4 后与四角同段）；
       · `settle` 段 delay = `--hero-stagger * 18`，故 21 步必须能整除剩余时长。
     data-state 本身在 CSS 里 0 引用，只作可观测的调试属性，视觉完全由关键帧驱动。 */
  function heroEnterMs() {
    return heroTotal() / 7;
  }

  function clearTimers() {
    for (var i = 0; i < timers.length; i++) {
      try { window.clearTimeout(timers[i]); } catch (e) { /* 忽略 */ }
    }
    timers = [];
  }

  function tag(node) {
    return node && node.tagName ? String(node.tagName).toLowerCase() : "";
  }

  /* 从点击目标向上找 <a class="ccard">（不依赖 Element.closest，兼容老浏览器） */
  function cardOf(node) {
    while (node && node !== document) {
      if (tag(node) === "a" && String(node.className || "").indexOf("ccard") >= 0) {
        return node;
      }
      node = node.parentNode;
    }
    return null;
  }

  /* 实体 id = href 末段的 <数字>.html（94/94 可解析；解析失败则不播） */
  function cardId(a) {
    var href = String(a.getAttribute("href") || "");
    var p = href.split("#")[0].split("?")[0];
    var seg = p.substring(p.lastIndexOf("/") + 1);
    var m = /^([0-9]+)\.html$/i.exec(seg);
    return m ? m[1] : "";
  }

  /* pages/ 之前的前缀（角色总索引页实测为 "../../"），用于拼 assets 路径 */
  function upOf(href) {
    var i = String(href).indexOf("pages/");
    return i > 0 ? String(href).substring(0, i) : "";
  }

  function el(name, cls, txt) {
    var n = document.createElement(name);
    if (cls) n.className = cls;
    if (txt != null) n.textContent = txt;
    return n;
  }

  function txtOf(root, sel) {
    if (!root || !root.querySelector) return "";
    var n = root.querySelector(sel);
    return n && n.textContent ? String(n.textContent).replace(/^\s+|\s+$/g, "") : "";
  }

  function attrOf(node, name) {
    return node && node.getAttribute ? String(node.getAttribute(name) || "") : "";
  }

  /* 剪影降级节点：纯 CSS data URI，零请求 */
  function silhouette() {
    return el("span", "hero-art hero-art-sil");
  }

  function buildOverlay(a) {
    var href = attrOf(a, "href");
    var id = cardId(a);
    var up = upOf(href);
    var li = a.parentNode;

    var o = el("div", "hero-overlay");
    o.setAttribute("aria-hidden", "true");
    o.setAttribute("data-state", "enter");

    var stage = el("div", "hero-stage");
    stage.appendChild(el("span", "hero-frame"));
    stage.appendChild(el("span", "hero-spine"));
    stage.appendChild(el("span", "hero-br hero-br-tl"));
    stage.appendChild(el("span", "hero-br hero-br-tr"));
    stage.appendChild(el("span", "hero-br hero-br-bl"));
    stage.appendChild(el("span", "hero-br hero-br-br"));

    /* 主视觉：先放已在缓存里的 avatar（首帧即有形），256px 立绘加载完再叠上去 */
    var wrap = el("div", "hero-art-wrap");
    var icon = a.querySelector ? a.querySelector("img.cicon") : null;
    var iconSrc = icon ? attrOf(icon, "src") : "";
    if (iconSrc && id && up) {
      var base = el("img", "hero-art hero-art-base");
      base.setAttribute("src", iconSrc);
      base.setAttribute("alt", "");
      wrap.appendChild(base);

      var top = el("img", "hero-art hero-art-top");
      top.setAttribute("alt", "");
      top.onload = function () {
        top.className = "hero-art hero-art-top is-ready";
      };
      top.onerror = function () {
        /* 立绘缺失：撤掉这一层，露出下面已缓存的小图，绝不出现坏图图标 */
        if (top.parentNode) top.parentNode.removeChild(top);
      };
      top.setAttribute("src", up + "assets/icons/character/" + id + ".png");
      wrap.appendChild(top);
    } else {
      /* 无 avatar 图标的那 4 个角色：连请求都不发，直接剪影 */
      wrap.appendChild(silhouette());
    }
    stage.appendChild(wrap);

    var name = txtOf(a, ".cname") || attrOf(a, "aria-label");
    if (name) stage.appendChild(el("p", "hero-name", name));

    /* 数据条：优先用 li 上的 data-*，回退到 .csub 按「·」切；解析失败的整行不出现 */
    var elem = attrOf(li, "data-element");
    var path = attrOf(li, "data-path");
    var star = attrOf(li, "data-rarity") || txtOf(a, ".cstar");
    if (!elem || !path) {
      var parts = txtOf(a, ".csub").split("·");
      if (!elem) elem = parts[0] || "";
      if (!path) path = parts[1] || "";
    }
    var rows = [["属性", elem], ["命途", path], ["星级", star]];
    var shown = 0;
    var ul = el("ul", "hero-stats");
    for (var i = 0; i < rows.length; i++) {
      if (!rows[i][1]) continue;
      var line = el("li", "hero-stat");
      line.appendChild(el("span", "hero-k", rows[i][0]));
      line.appendChild(document.createElement("b")).textContent = rows[i][1];
      ul.appendChild(line);
      shown++;
    }
    if (shown) stage.appendChild(ul);

    stage.appendChild(el("p", "hero-hint", "Esc / 点击 跳过"));
    o.appendChild(stage);

    /* 冷光扫过：整层宽度的窄条，由 overlay 的 overflow 裁住 */
    o.appendChild(el("span", "hero-sweep"));
    return o;
  }

  /* 播报节点挂在 body 上而不是 overlay 内：overlay 是 aria-hidden，
     放在里面读屏软件根本收不到（对设计样例的这一处做了修正）。 */
  /* #21-1 / #21-2：播报节点**单例化**，且遵循「先挂载空节点、下一帧再填文本」。
     旧实现每次 announce 都新建 <p aria-live>，连点 N 次会同时留 N 个空节点（节点泄漏）；
     且首条文本与节点同时插入时，部分读屏器（NVDA / VoiceOver）首次不播。
     现在：节点只建一次并常驻；同一文案重复播报先清空再填，保证每次都能被朗读。 */
  var liveNode = null;

  function live() {
    if (liveNode && liveNode.parentNode) return liveNode;
    liveNode = el("p", "sr-only");
    liveNode.setAttribute("role", "status");
    liveNode.setAttribute("aria-live", "polite");
    liveNode.setAttribute("aria-atomic", "true");
    document.body.appendChild(liveNode);   /* 空节点先入 DOM（首播前提） */
    return liveNode;
  }

  function announce(text) {
    try {
      var st = live();
      st.textContent = "";                 /* 清空 → 同文案也能再播一次 */
      var next = window.requestAnimationFrame || function (f) { return window.setTimeout(f, 16); };
      next(function () { st.textContent = text; });   /* 下一帧填文本 */
    } catch (e) { /* 播报不是关键路径 */ }
  }

  function dropOverlay() {
    clearTimers();
    if (overlay && overlay.parentNode) overlay.parentNode.removeChild(overlay);
    overlay = null;
  }

  function navigateOnce(href) {
    if (nav) return;
    nav = true;
    clearTimers();
    if (!href) { dropOverlay(); return; }
    try {
      window.location.assign(href);
    } catch (e) {
      try { window.location.href = href; } catch (e2) { /* 放弃 */ }
    }
  }

  function startHero(a, id) {
    var o = buildOverlay(a);
    document.body.appendChild(o);      /* 插入成功 = 后续动作安全的起点 */
    overlay = o;
    o.addEventListener("click", function () { navigateOnce(pendingHref); }, false);

    writeStore(id);                    /* 在 enter 状态记账：中途跳走/返回都不会重播 */
    announce(txtOf(a, ".cname") ? "正在打开 " + txtOf(a, ".cname") : "正在打开角色页");
    /* data-state 只是可观测的调试属性（视觉由 CSS 关键帧驱动）：enter → hero（3 步 = 120ms） */
    timers.push(window.setTimeout(function () {
      if (overlay === o) o.setAttribute("data-state", "hero");
    }, heroEnterMs()));
    timers.push(window.setTimeout(function () { navigateOnce(pendingHref); }, heroTotal()));
  }

  function onCardClick(e) {
    if (e.defaultPrevented) return;
    /* 修饰键 / 非主键：完全不拦截，「新标签打开」等原生能力优先 */
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (typeof e.button === "number" && e.button !== 0) return;

    var a = cardOf(e.target);
    if (!a) return;
    var href = attrOf(a, "href");
    if (!href) return;

    if (overlay) {                       /* 过场中再次触发：视为「跳过」 */
      pendingHref = href;
      if (e.preventDefault) e.preventDefault();
      navigateOnce(href);
      return;
    }
    if (reduceMotion()) {                /* reduced-motion：不插层、不记账，直接原生跳转 */
      try { a.className = a.className ? a.className + " hero-static" : "hero-static"; }
      catch (err) { /* 忽略 */ }
      return;
    }

    var id = cardId(a);
    if (!id) return;                      /* 解析不出实体 id → 原生跳转 */
    var seen = readStore();
    if (seen === null) return;            /* 存储不可用 → 视为已看过 */
    if (seen.indexOf(id) >= 0) return;     /* 本会话已播过 → 原生跳转（不重播） */

    pendingHref = href;
    try {
      startHero(a, id);
    } catch (err) {
      dropOverlay();                      /* 失败即清理，然后放行原生跳转 */
      return;
    }
    if (e.preventDefault) e.preventDefault();
  }

  function onKeyDown(e) {
    if (!overlay) return;
    var k = e.key || "";
    if (k !== "Escape" && k !== "Esc" && e.keyCode !== 27) return;
    if (e.preventDefault) e.preventDefault();
    navigateOnce(pendingHref);
  }

  /* 从详情页「返回」时 bfcache 可能带回残留过场层：清掉并复位 */
  function onPageShow(e) {
    if (!e || !e.persisted) return;
    dropOverlay();
    nav = false;
    pendingHref = "";
  }

  /* 首屏即建好播报节点：保证「点击之前节点已存在」，首条播报不会因同时插入而丢失 */
  try { live(); } catch (e) { /* 忽略 */ }

  panel.addEventListener("click", onCardClick, false);
  document.addEventListener("keydown", onKeyDown, true);
  window.addEventListener("pageshow", onPageShow, false);
})();
