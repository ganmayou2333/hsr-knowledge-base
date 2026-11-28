/* timeline.js — 剧情时间线的**增量增强**（W-4.6-85 · 命路歧图式区域路线图适配）
 *
 * 设计原则：静态优先。
 *   - 区域路线图本体（.ta-map / .ta-lane / .ta-node / .ta-branches）、子任务展开（<details>）
 *     全部由 build_wiki.py 静态渲染 → 无 JS 也可读；
 *   - 本脚本只做一件静态做不到的事：**按大版本段筛选**（1.x / 2.x / 3.x / 4.x）；
 *   - 因此筛选条由 JS 动态插入 —— 无 JS 时不会出现点了没反应的死按钮。
 *
 * 零依赖 · 不请求网络 · 不改动任何静态内容。
 */
(function () {
  "use strict";

  var root = document.getElementById("timeline-root");
  if (!root) return;

  var map = root.querySelector("ol.ta-map");
  if (!map) return;

  /* 主干 li.ta-trunk 与枝条 li.ta-branch 同为 li.ta-node（枝条嵌在 ol.ta-branches 里，
     querySelectorAll 会一并拿到），正好就是待筛选的全部剧情单元 */
  var nodes = Array.prototype.slice.call(root.querySelectorAll("li.ta-node"));
  if (!nodes.length) return;

  /* 每个结点所属的区域容器（li.closest(".ta-lane")），去重后备用 */
  var lanes = [];
  nodes.forEach(function (li) {
    var lane = li.closest(".ta-lane");
    if (lane && lanes.indexOf(lane) === -1) lanes.push(lane);
  });

  /* 按出现顺序收集大版本段（数据已按官方发布顺序排好） */
  var majors = [];
  nodes.forEach(function (li) {
    var m = (li.getAttribute("data-major") || "").trim();
    if (!m) return;
    if (majors.indexOf(m) === -1) majors.push(m);
  });

  /* 错峰入场序号：只在可见结点之间连续递增，跨 lane 不回零 */
  function stagger() {
    var i = 0;
    nodes.forEach(function (li) {
      if (li.hidden) return;
      li.style.setProperty("--i", i);
      i++;
    });
  }

  if (majors.length < 2) {
    /* 只有一个大版本段时筛选没有意义，直接不插筛选条 */
    stagger();
    return;
  }

  var bar = document.createElement("div");
  bar.className = "tl-filters";
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", "按版本段筛选剧情时间线");

  var info = document.createElement("p");
  info.className = "tl-count";
  info.setAttribute("aria-live", "polite");

  var buttons = [];

  function apply(value) {
    /* 1) 命中判定：命中数 shown 只统计「本身属于该版本段」的结点 */
    var shown = 0;
    nodes.forEach(function (li) {
      var m = (li.getAttribute("data-major") || "").trim();
      var hit = value === "all" || m === value;
      li.hidden = !hit;
      li.removeAttribute("data-tl-ctx");
      if (hit) shown++;
    });

    /* 2) 枝条嵌在主干 li 内：命中的枝条若祖先干被隐藏，会被祖先的 display:none 一起吞掉
          （实测：匹诺康尼 2.0 干挂着 3.8 终幕，筛 3.x 时枝条会消失）→ 把祖先干保留为「路线语境」 */
    nodes.forEach(function (li) {
      if (li.hidden) return;
      var p = li.parentElement;
      while (p && p !== root) {
        if (p.classList && p.classList.contains("ta-node") && p.hidden) {
          p.hidden = false;
          p.setAttribute("data-tl-ctx", "1");
        }
        p = p.parentElement;
      }
    });

    /* 3) 区域容器跟着结点走：全隐则隐（否则留下空区域头和空脊线），有任一结点可见则显 */
    lanes.forEach(function (lane) {
      var any = false;
      var peers = lane.querySelectorAll("li.ta-node");
      for (var k = 0; k < peers.length; k++) {
        if (!peers[k].hidden) { any = true; break; }
      }
      lane.hidden = !any;
    });

    buttons.forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-major") === value ? "true" : "false");
    });
    info.textContent =
      value === "all"
        ? "显示全部 " + shown + " 个剧情单元"
        : "显示 " + value + ".x 的 " + shown + " 个剧情单元";

    /* 4) 错峰序号按「当前可见」重排 */
    stagger();
  }

  function makeButton(label, value) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.setAttribute("data-major", value);
    b.setAttribute("aria-pressed", "false");
    b.addEventListener("click", function () { apply(value); });
    bar.appendChild(b);
    buttons.push(b);
    return b;
  }

  makeButton("全部", "all");
  majors.forEach(function (m) { makeButton(m + ".x", m); });

  root.insertBefore(info, map);
  root.insertBefore(bar, info);

  apply("all");
})();
