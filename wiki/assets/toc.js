// 目录增强：宽屏把「本页目录」展开为右侧粘性栏，窄屏保持折叠；
// 滚动时标记当前章节（aria-current），键盘与读屏可用。
// 零依赖、无外部资源；页面没有 .page-toc 时直接退出。
(function () {
  'use strict';

  function ready(fn) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  ready(function () {
    var nav = document.querySelector('.page-toc');
    if (!nav) return;

    var det = nav.querySelector('details');
    var links = Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));
    if (!links.length) return;

    // ---- 宽屏展开 / 窄屏折叠：只在跨过断点时改写，避免覆盖用户的手动开合 ----
    var wide = window.matchMedia ? window.matchMedia('(min-width:1200px)') : null;
    var lastWide = null;
    function syncMode() {
      if (!wide || !det) return;
      if (wide.matches !== lastWide) {
        det.open = wide.matches;
        lastWide = wide.matches;
      }
    }
    syncMode();
    if (wide) {
      if (wide.addEventListener) wide.addEventListener('change', syncMode);
      else if (wide.addListener) wide.addListener(syncMode);
    }

    // ---- 当前章节：把离文档顶部最近的一节标为当前 ----
    var byId = {};
    var targets = [];
    links.forEach(function (a) {
      var id = a.getAttribute('href').slice(1);
      if (!id) return;
      try { id = decodeURIComponent(id); } catch (e) { /* 保留原值 */ }
      var el = document.getElementById(id);
      if (!el) return;
      byId[id] = a;
      targets.push(el);
    });
    if (!targets.length || !window.IntersectionObserver) return;

    var current = null;
    function setCurrent(id) {
      if (id === current) return;
      if (current && byId[current]) byId[current].removeAttribute('aria-current');
      current = id;
      if (byId[id]) byId[id].setAttribute('aria-current', 'true');
    }

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) setCurrent(e.target.id);
      });
    }, { rootMargin: '-72px 0px -75% 0px', threshold: 0 });
    targets.forEach(function (t) { io.observe(t); });
  });
})();
