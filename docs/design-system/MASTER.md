# 设计系统 · 站点实例（hsr-knowledge-base）

> 权威级别：**站点实例**。基线在织识（Wikiloom）模板仓库 `design-system/wikiloom/MASTER.md`。
> 本文件**只写该站点的令牌覆盖值、特例与验收命令**；通用规则见基线。冲突时以本文件显式写出的「覆盖」为准，并回基线登记。

- 基线版本：0.1.0
- 状态：已定稿（2026-12-04 四轮设计评审）
- 站点：<https://ganmayou2333.github.io/hsr-knowledge-base/>
- 性质：非官方非商业同人整理，代码与编排 AGPL-3.0，游戏美术版权归米哈游

---

## 1. 站点特例

| # | 特例 | 规定 |
|---|---|---|
| S-1 | **六禁** | 无圆角 / 无阴影 / 无渐变 / 无非图标图片 / 无外链脚本 / 无外链样式（含外链字体）。由 `tools/verify_site.py` 机械校验，违反即构建失败。 |
| S-2 | **图标不入库** | 游戏图标在构建时从第三方仓库浅克隆拉取，**不随本仓库分发**；克隆失败 → 占位图降级继续构建 + 明确报错（见 `.github/workflows/pages.yml`）。仓库内不得出现图标二进制。 |
| S-3 | **零依赖 + `file://` 可开** | 站点为纯静态产物，不引运行时 npm 依赖、不引 CDN，`wiki/index.html` 双击可开。检索分片方案必须同时满足这一点。 |
| S-4 | **死链 = 0** | 数据区死链为 0，且校验报告与独立复算结果一致（`tools/verify_site.py` 的 `[4]`）。 |
| S-5 | **规模数字实测** | 页数、索引体积、字数、条数一律由 `wiki/build_wiki.py` 产出，不得手写（ADR-0011）。 |
| S-6 | **署名不可删** | 页脚保留：© 米哈游版权所有 · 非官方非商业同人整理 · AGPL-3.0（仅覆盖代码与编排）· 图标来自 StarRailRes。 |

## 2. 令牌覆盖

| 令牌 | 覆盖值 | 理由 |
|---|---|---|
| `--accent` | 亮 `#E30613` / 暗 `#FF4D4D` | **仅**表示可点链接与死链。红不表示选中。 |
| `--hi` | 亮 `#0A6E8C` / 暗 `#6FE3FF` | **仅**表示当前选中、当前节、高光。 |
| `--cut` | 8px（双对角） | 壳层切角基元，正文层不使用。 |
| 正文宽度 | `72ch` | 与基线 68–72ch 区间一致，沿用现值。 |
| 正文行高 | 1.75（现为 1.6，本次调高） | 纸面长文。 |
| 字体 | `system-ui, "Microsoft YaHei"` + 等宽 `"Helvetica Neue"` | 六禁禁外链字体；不引入设计库推荐的 Inter / Atkinson Hyperlegible。 |

> **红线（实测）**：`#E30613` 在浅灰底 `#F1F3F7` 上仅 **4.39:1**，低于 4.5。灰底上的红链接必须改用 `#B3121F`（6.95:1）或把底改纯白。

## 3. 校验器冻结面（改动前必读）

校验器对生成 HTML 做**字面量精确匹配**，视觉重构最易在此翻车：

| 冻结项 | 位置（**本仓 main + #79 + #80 合并后**的行号） | 含义 |
|---|---|---|
| `class="citem"` | `verify_site.py:646` | 计数须等于条目数，不能给 `li` 加修饰类 |
| `<a class="ccard" href=` | `verify_site.py:655` | 前缀不可变，否则 href 校验静默跳过（假绿） |
| `icon-fallback` | `verify_site.py:681-685` | 缺图分支类名不可改 |
| `<img>` 的 `src` 必含 `assets/icons/` | `verify_site.py:689-693` | 不得引入非图标图片 |
| head 内 `<noscript><style>` | `verify_site.py:670-673` | 内容精确匹配，不可追加规则；无脚本兜底样式必须走 `style.css` |
| `<noscript>` 后紧跟 `<p class="cp-noscript">` | `verify_site.py:671` | 中间不可插入元素 |
| `<nav class="crumbs">` + `" / "` + `首页 / ` | `verify_site.py:114-116` | 面包屑不可加类、不可改分隔符 |
| `<table>` 后紧跟 `<thead>` | `verify_site.py:326-330` | **表格不可包容器**；移动端宽表改用正文容器级 `overflow-x` |
| `@media(max-width:640px)` 内 `.sidenav{max-height` | `verify_site.py:366` | 字面相邻，空格敏感 |
| `@media print{}` 内须有 `display:none` | `verify_site.py:392-397` | 打印段可重排但须保留 |
| `theme.js` 须含 `matchMedia` / `max-width:640px` / `.sidenav details` | `verify_site.py:360-362` | 主题脚本不改 |
| 首页 `dash-root/dash-version/dash-pages/dash-updated/dash-recent`、`class="quick"`、`class="quick-a"`、`dash-empty`、`assets/home.js`、`data/stats.js` | `verify_site.py:506-512` | 首页 DOM 结构不可动，视觉只改 CSS |
| `#search` 的 `aria-label` / `role="combobox"` / `aria-controls`；`#results` 的 `role="listbox"` | `verify_site.py:344-351`、`242-250` | 搜索框只可改样式与行为，属性不可删 |
| `class="tl-item"` 计数、`id="timeline-root"` 恰 1 页且在 `<div class="prose` 之前 | `verify_site.py:430-438` | 时间线不加类、不加包装层 |
| `<h1>` 文本 == `<title>` 去后缀 | `verify_site.py:86-101` | 标题文案不动 |

## 4. 本次重构的既定决策（2026-12-04）

| # | 决策 | 结论 |
|---|---|---|
| D-1 | 重构范围 | **全站视觉重开**：形状语言、信息密度、层级与组件规格重做；**色板与高光语义沿用** R1（红=链接/死链，青=选中/高光） |
| D-2 | 视觉语言 | **双语言**：壳层=数据台（切角、细线、等宽数字、高密度）；正文层=纸面长文（弱装饰、留白、1px 细分隔） |
| D-3 | 落点代码 | **现行 Python 生成器**（`wiki/build_wiki.py` + `wiki/assets/*` + `wiki/index.html`）；迁移中的 VitePress 系统不在本次范围 |
| D-4 | 检索实现 | **自研分片全文索引**：首屏轻量索引（标题+路径+类目+语言+摘要），命中不足时按类目懒加载全文分片；保持即时 combobox |
| D-5 | 检索预算 | 首屏索引 ≤ **2.5 MB**；单个全文分片 ≤ **1 MB**；全文索引总量 ≤ **40 MB**（数字由生成器实测产出） |
| D-6 | 内容页目录 | 桌面**右侧粘性目录**（≥1200px）；窄屏折叠为**顶部可展开目录**；正文 72ch |
| D-7 | 移动端宽表 | 正文容器级横向滚动，**不给 `<table>` 包容器**（避开结构冻结面） |
| D-8 | hero 过场 | **保留状态机，重做视觉**：去掉网格纹理底与整块扫光，改为细线生长 + 元素错峰淡入 |
| D-9 | 打印 | **纯文档**：隐藏交互件与导航，目录在打印时展开为静态列表，保留正文/表格/面包屑/署名 |
| D-10 | 交付拆分 | **3 个 PR**：①设计真相源 ②内容页阅读层 ③分片全文索引；每个 PR 各自过验收 |
| D-11 | 打印/验收同步 | 每次 PR 均跑六禁、死链、浏览器检查、响应式截图（375/768/1024/1440 × 浅/深） |
| D-12 | 分类导航默认态 | **默认收起**（桌面与窄屏一致）：13 项分类导航曾把首屏占满、标题被推到折叠线以下；用户手动展开的选择存 `localStorage`（`hsr-nav-open`），窄屏强制收起 |
| D-13 | hero 视觉落地 | D-8 已实装：网格纹理底与整块扫光撤掉，改为顶边 2px 高光线沿边生长（只动 transform/opacity）；`--ui-grid` token 随之成为死代码，已移除；状态机与无障碍语义不变 |
| D-14 | 分片加载纪律 | 命中不足（<5 条）且关键词 ≥2 字符时后台懒加载全文分片；**单字符（多为错别字）不触发**，避免为一次手滑拉起 6.3 MB 全文索引 |
| D-15 | 键盘焦点保护 | 后台分片到达会触发增量重算；重算前记住选中项 href，重算后按 href 恢复 `aria-selected` / `aria-activedescendant`；若该条掉出前 50，则补回列表末尾——**后台加载不得打断当前键盘焦点** |
| D-16 | 右侧目录的浏览器前提 | 右侧栏依赖 `:has()`（Chrome/Edge 105+、Safari 15.4+、Firefox 121+）。不支持 `:has()` 的浏览器**回落为窄屏形态**（顶部可展开目录），正文与检索不受影响 |
| D-17 | 新增验收项 | `verify_site.py` 增设 `[17] 阅读层`、`[18] 全文分片`；新增 `tools/test_content_reading.py`（11 项）、`tools/test_search_shards.py`（7 项） |

## 5. 验收命令（每次 PR 必跑）

```powershell
python wiki/build_wiki.py          # 重新生成（规模数字与分片由此产出）
python tools/verify_site.py        # 六禁 = 0、死链 = 0、结构冻结面全绿（现 18 项）
python tools/check_quality.py      # 数据区失效链接基线
python tools/verify_docs.py
python -m unittest tools.test_wiki_search tools.test_content_reading tools.test_search_shards tools.test_quality_gate -v
node --check wiki/assets/app.js
node --check wiki/assets/home.js
node --check wiki/assets/toc.js
node --check wiki/assets/character-panel.js
node tools/test_wiki_browser.mjs   # 1280×800 / 600×900 / 390×900，浅深两色
```

> `tools/test_wiki_browser.mjs` 需 Node.js 22+ 与 Chrome/Edge；路径按本机安装位置调整。

## 6. 与基线的差异登记

| 差异 | 原因 |
|---|---|
| 正文行高 1.75（基线建议）→ 实装 1.75 | 一致，无差异 |
| 表格不可包容器 | 站点校验器结构冻结面所致（基线通用形态未覆盖此约束） |
| 字体不用设计库推荐族 | 六禁禁外链字体，需自托管字体二进制，暂不决策 |
| 检索分片按站点类目切分 | 站点有 13 个顶层类目与 5 种语言，基线的通用切分规则在此细化为站点实现 |
| 分片加载门槛加「关键词 ≥2 字符」 | 基线只规定「命中不足时补全」；站点实测单字符多为错别字，补上长度门槛避免 6.3 MB 的无谓加载 |
| 目录改用「桌面右侧栏 / 窄屏顶部折叠」双形态 | 基线 §5 写的是单形态；站点实测 1120px 容器内右侧栏与正文并排更利于定位，故按 D-6 定为双形态 |
| 打印时目录展开为静态列表 | 基线 §8 已要求「目录展开为静态章节列表」，站点实现与基线一致（非差异，记录以便对齐） |
| Cloudflare 镜像同样产出分片 | `deploy-cloudflare.yml` 同样执行 `wiki/build_wiki.py`，镜像与 Pages 站产物一致，全文检索在镜像上不退化 |
