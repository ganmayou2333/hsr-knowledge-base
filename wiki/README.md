# HSR 静态 Wiki

零依赖静态站，`file://` 可直接打开 `index.html`。

## 本地预览

直接双击 `wiki/index.html`，或：

```powershell
# 重新生成
python wiki/build_wiki.py
```

## 目录

- `index.html` 首页（搜索 + 导航）
- `assets/` 样式与脚本
- `build_wiki.py` 生成器（扫描 `data/zh_cn/` 全量 md）
- `pages/`（生成物，已 gitignore）
- `data/titles.js`、`data/link_report.js`（生成物，已 gitignore）

## GitHub Pages

- 站点：https://ganmayou2333.github.io/hsr-knowledge-base/
- `.github/workflows/pages.yml` 在 push 到 `main` 时先运行质量检查，通过后浅克隆 SRR → copy_icons.py → build_wiki.py 并发布。PR 也运行相同的质量检查；是否阻止合并取决于仓库的保护规则。
- 首次需在仓库 Settings → Pages 选 GitHub Actions 来源。
- 图标在构建时从 StarRailRes 拉取，**不入版本库**（`.gitignore` 排除，`git ls-files '*.png'` = 0），但**随站点产物对外发布**（Pages 站点与 PR 检查产物均含 `icon/**`）；站点须随产物附 AGPL-3.0 全文与 StarRailRes 版权声明。

## Cloudflare Pages 备用站

主站仍是 GitHub Pages；Cloudflare Pages 只做**镜像**（B 站），与主站共用**同一次构建产物**，因此两边内容必然一致。

- 触发：`pages.yml` 的 `build` job 在发布 GitHub Pages 的同时，把同一份 `wiki/` 另存为 artifact `wiki-site`（保留 3 天）；`cloudflare` job 下载该 artifact 后用 `wrangler pages deploy` 上传，**不重复构建**。
- **默认关闭**：只有仓库 Settings → Variables 里设了 `CLOUDFLARE_ENABLED=true` 才会执行，否则该 job 整体跳过——主站发布不会因为备用站未配置而失败。
- 一次性配置：
  1. Cloudflare 控制台 → Workers & Pages → 创建 Pages 项目（名称默认 `hsr-knowledge-base`，与工作流里的 `CLOUDFLARE_PROJECT` 一致；Cloudflare 侧创建时选「Direct Upload」即可，不需要连 Git）。
  2. 仓库 Settings → Secrets and variables → Actions：
     - Secrets：`CLOUDFLARE_API_TOKEN`（权限只需「编辑 Cloudflare Pages」）、`CLOUDFLARE_ACCOUNT_ID`；
     - Variables：`CLOUDFLARE_ENABLED = true`，可选 `CLOUDFLARE_PROJECT`。
- 容量口径：当前产物 **8,492 个文件 / 约 80 MB**，在 Cloudflare Pages 免费额度内（**20,000 文件/次部署**、单文件 25 MiB、带宽不限）。
- **注意**：Cloudflare Pages 的 20,000 文件上限对多语言扩张是硬约束。当前站点只生成 `zh_cn`（6,872 页）；若将来把 `data/` 下的 en_us / zh_tw / ja_jp / ko_kr 也都生成页面，页面数约 ×5 ≈ 34,000，会超过上限——那时需拆成多个 Pages 项目，或继续只用 GitHub Pages。
- 备用站与主站是不同域名，**已分享出去的链接不会随切换自动生效**；若要正式切换，需在 Cloudflare 侧配 `_redirects` 把旧路径重定向过去。

## 搜索与检查



- 搜索索引由构建脚本生成，包含标题、路径和每篇正文开头最多 240 字的可读摘要；摘要之外的正文不会命中。无需网络，支持 `file://`；禁用 JavaScript 时仍可浏览分类和正文。
- 2026-11-20 本地完整数据集生成的 `titles.js` 为 2,096,808 字节；文件大小随收录内容变化，干净检出可能不同。
- 以下命令在仓库根目录执行；`check_quality.py` 对已记录的数据区失效链接使用精确基线，新增失效链接或字段异常会失败。修复基线中的链接后，应同时更新基线。

```powershell
python wiki/build_wiki.py
python tools/check_quality.py
python tools/verify_site.py
python tools/verify_docs.py
python -m unittest tools.test_wiki_search tools.test_quality_gate tools.test_preview_review tools.test_preview_review_server tools.test_preview_artifact tools.test_package_preview tools.test_preview_bundle tools.test_stage_preview tools.test_trusted_quality tools.test_preview_catalog tools.test_reconcile_previews tools.test_preview_release tools.test_verify_preview_publication -v
node --check wiki/assets/app.js
node --check wiki/assets/home.js
node --check preview_shell/shell.js
node --check preview_shell/frame.js
$env:WIKI_BROWSER = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
node tools/test_preview_browser.mjs
node tools/test_preview_browser.mjs --external
node tools/test_preview_browser.mjs --transient-object
node tools/test_preview_browser.mjs --service
node tools/test_preview_browser.mjs --service --service-initial-failure
node tools/test_preview_wiki.mjs
node tools/test_wiki_browser.mjs
```

浏览器检查需要 Node.js 22 或更新版本与 Chrome/Edge，路径按本机安装位置调整。它使用 `file://` 检查 1280×800、600×900 和 390×900 视口、正文摘要检索、键盘打开、减少动态效果及禁用 JavaScript 后的浏览。
真实 Wiki 预览检查需要先生成站点并复制图标；PR 自动检查会准备这些素材。

`preview_shell/` 和 `tools/preview_bundle.py` 是隔离预览的实验性组件，尚无可信发布流程，不应直接部署为公开预览。浏览器测试覆盖隔离、主动跳转、基本导航和过期隐藏；外层内容安全策略限制框架跳转，已在 Chromium 内核浏览器验证。正式发布前仍需验证目标浏览器兼容性并完成发布流程与安全审查。

`python -m tools.stage_preview OWNER/REPO PR编号 构建运行编号 输出目录 --trusted-run 独立检查运行编号` 可将指定 PR 的检查产物转换成仅含 JSON 的新本地目录。必须从独立可信的检出运行；它要求独立数据检查与当前 PR 版本匹配，该检查已在 GitHub 默认分支启用，但尚未接入最终发布；外部 fork 的运行关联仍需解决。转换后的目录不会自动发布，也不能代替实时状态校验、清理和外部 PR 的完整安全审查。

`python -I /可信检出/tools/trusted_quality.py /只读PR检出` 使用可信检出的数据检查脚本和基线检查 PR 数据。应在无发布凭据、资源受限的环境运行，且检查期间 PR 检出不可被修改；该检查器尚未接入可信发布流程，不能单独作为预览发布授权。

`python -m tools.preview_catalog OWNER/REPO 预览输入目录 可信页面目录 输出目录` 能将多个已暂存预览组装到新的本地目录；已关闭或过期的 PR 不会出现在新目录中。输入按 PR 编号分目录，输出目录必须不存在。它只组装，不执行部署或定期清理；上线仍需要可信发布、状态刷新与清理触发机制。

组装时会尝试从可信环境生成审核快照。静态页面只有在快照未满 15 分钟、提交一致且 GitHub 当前审核记录与快照一致时才显示「已有人工批准（快照，可能延迟）」；请求失败、快照过期或记录变化时显示未经人工审查。审核者权限变化可能在快照到期前滞后；15 分钟是有效期上限，不保证刷新频率。自动发布尚未部署，因此不能认为审核状态同步已完成。

`python -m tools.preview_review_server OWNER/REPO --site 已组装目录` 提供实验性的预览页面和只读审核接口，默认仅监听本机。上线需要同源 HTTPS 反向代理及限流；服务只使用可查询审核者权限的只读 GitHub 凭据，不得持有发布凭据。此服务尚未部署，GitHub Pages 本身不能运行它。

独立数据检查与公开预览的剩余接入条件见 [预览运行说明](../docs/preview-operations.md)。

---

## 素材范围与署名

- 本站**仅发布 `icon/**` 图标**（头像 / 立绘 / 光锥 / 遗器 / 物品 / 奇物），**不发布**游戏字体与 `image/**` 高清大图。
- 图标当前在构建时从 [StarRailRes](https://github.com/Mar-7th/StarRailRes)（AGPL-3.0）拉取：**不入版本库**（`.gitignore` 排除，`git ls-files '*.png'` = 0），但**随站点产物对外发布**（Pages 站点与 PR 检查产物均含 `icon/**`）；站点须随产物附 AGPL-3.0 全文与 StarRailRes 版权声明。
- StarRailRes 是模拟宇宙数据的**主数据源**（已入库、逐文件标注来源）；「仅作核验」是**规划中、尚未实施**（D10）。
- 页脚须保留：`© 米哈游版权所有 · 非官方非商业同人整理 · AGPL-3.0（仅覆盖代码与编排）· 图标来自 StarRailRes`。
