# Wiki PR 隔离公开预览与审查状态：验收盘点（issue #36）

> 状态日期：2026-11-28。基线：`origin/main` f17826962。分支：`issue/36`。
> 性质：本地代码、测试与文档盘点。未部署、未推送、未创建或修改 PR、未修改任何 GitHub 设置（ruleset、分支保护、协作者、secrets、Pages、environments），未评论或关闭 issue。GitHub 仅做只读 GET 查询。
> 与既有证据的关系：`docs/evidence/preview-status-2026-11-28.md` 是同日的四 issue 只读取证（其中 E 编号在本文中沿用）。本文件逐条对照 #36 的验收清单，并记录本次运行的测试结果、代码复核和一处已修复的缺陷。

## 一、三条边界

1. **代码合并不等于已部署**：实现进入 `main` 不代表预览仓库已切换发布来源，也不代表真实预览可访问。
2. **本地测试不等于真实 GitHub 事件**：模拟元数据、模拟事件、内存中改状态，都不能替代真实 fork、真实审批、真实关闭或合并。
3. **自动检查通过不等于人工独立审查**：自动检查或作者本人的审查不能替代非作者、具备权限的独立审查。

## 二、本次只读查询的线上状态

| 项 | 结果 |
|---|---|
| 正式站 `ganmayou2333/hsr-knowledge-base` Pages | `build_type=workflow`，`source=main:/`，地址 `https://ganmayou2333.github.io/hsr-knowledge-base/`。与 `.github/workflows/pages.yml` 的正式站部署一致，未被预览覆盖。 |
| 预览仓库 `ganmayou2333/hsr-knowledge-base-preview` Pages | `build_type=legacy`，`source=main:/`，`status=built`。占位页内容见证据文件 E10，本次未重新抓取。 |
| 预览仓库 Actions secrets | 0 个。`SOURCE_READ_TOKEN` 尚未创建。 |
| 主仓库开放中的 PR（`pulls?state=open`） | 0 个。本次没有可用于多 PR 并存、审批、撤销或关闭观察的真实 PR，且不得为此创建 PR。 |
| issue #36 | `state=open`，最后更新 2026-11-28T04:05:26Z。 |

## 三、验收项逐条盘点

### 验收 1：仅检查通过的当前 PR 版本可预览；新增提交和检查失败时不显示过时版本为已通过

**判定：代码与本地测试已具备；线上真实 PR 验证未完成（阻塞）。**

已有实现：
- `tools/reconcile_previews.py` 的 `latest_run`：按 PR 头 SHA 选取最新运行，失败、进行中和重跑均保守处理；`reconcile` 要求 `wiki-quality.yml` 与 `wiki-trusted-data.yml` 的最新运行都为 `completed` 且 `success`，并调用 `trusted_check`。
- `tools/stage_preview.py` 的 `stage`（内部 `metadata`）：暂存前、下载后、转换后三次重新查询 PR 与运行列表。
- `tools/preview_catalog.py` 的 `metadata`：组装目录时复核 PR 头与目标版本、运行与可信运行。
- `tools/verify_preview_publication.py` 的 `verify_preview`：发布前复核最新运行，任一较新或失败的检查都会拒绝该 PR。
- `preview_shell/shell.js` 的 `verify`、`latestRun`：浏览器按最新运行与 `main` SHA 复核，不一致即调用 `fail` 隐藏预览。

已有测试（本次运行，结果见第五节）：
- `tools.test_reconcile_previews`：15 项通过，含 `test_newer_failed_or_running_check_does_not_reuse_old_success`、`test_old_rerun_never_displaces_newer_failure`、`test_duplicate_run_across_pages_cannot_hide_a_failure_or_rerun`。
- `tools.test_preview_catalog`（含 `test_multiple_prs_remain_and_closed_or_stale_previews_disappear`）与 `tools.test_verify_preview_publication`（含 `test_new_or_failed_check_rejects_old_preview`）通过。
- `tools/test_preview_browser.mjs` 默认模式通过：内部 PR 路径下，较新的失败构建或进行中的可信检查会隐藏预览，恢复后可见；头提交过期和 `main` 移动也会隐藏预览。

未验证（依赖外部条件）：
- 真实 PR 新增提交、检查失败时，线上预览的实际表现。需要预览站真实部署（#40），以及可靠的 PR 与运行关联（#41）。
- 证据 E11 显示，14 次真实 `pull_request_target` 运行的 `pull_requests` 字段全部为空。`latest_run` 遇到这种情况会抛出 `MissingRunAssociation`，该 PR 被跳过。这意味着当前无法对外部或内部 PR 完成端到端验证。

### 验收 2：正式站和多个预览同时可用，关闭和合并后预览被清理

**判定：正式站与预览站已确认为两个仓库、两套 Pages；多 PR 目录与关闭剔除有单元测试；线上多 PR 并存和关闭清理未验证。**

已有实现：
- `tools/preview_catalog.py` 的 `assemble`：每次从全部 bundle 全量重建目录，目录名为 PR 号；`metadata` 对已关闭的 PR 返回 `False`，该 PR 不被收录。
- `tools/reconcile_previews.py` 的 `reconcile`：只发现当前 `state=open` 的 PR。
- `tools/preview_release.py` 的 `prune`、`publish`：本机专用目录上的原子切换，只清理带本项目标识且满 10 分钟的旧版本，并保留上一版本（本机路径，非 Pages 线上行为）。
- `docs/templates/preview-pages-workflow.yml`：供预览仓库使用的模板，每 10 分钟全量整理后部署。模板注释明确禁止安装到正式站仓库。
- `.github/workflows/pages.yml`：正式站部署，仅在 `main` 推送时运行。

已有测试（均通过）：
- `tools.test_preview_catalog.test_multiple_prs_remain_and_closed_or_stale_previews_disappear`
- `tools.test_preview_release`：`test_only_old_owned_releases_are_pruned`、`test_switches_only_after_validation_and_keeps_previous`、`test_final_verification_failure_keeps_previous_release`、`test_unlisted_preview_is_never_activated`
- `tools.test_verify_preview_publication`：4 项

未验证（需要 GitHub 设置或真实 PR）：
- 预览仓库 Pages 来源切换到 GitHub Actions、安装模板、配置 `SOURCE_READ_TOKEN`（需维护者创建最小权限只读凭据）。当前 Pages 为 `legacy`，secrets 为 0。
- 真实多 PR 并存、关闭、合并后的清理，以及失败时保留可恢复版本。当前没有开放的 PR。

### 验收 3：审批、撤销及新提交均能正确反映，信息不可由 PR 页面伪造

**判定：代码与本地测试已具备；真实 Pages、真实审批事件和限流行为未验证。存在两处需要维护者决策的语义问题（见第四节）。**

已有实现：
- `tools/preview_review.py` 的 `approved_for_head`：只认非作者、具备 `write`/`maintain`/`admin` 权限、`commit_id` 等于当前头提交的最新 `APPROVED`；最新的 `CHANGES_REQUESTED` 优先；权限查询失败不计为批准。`snapshot` 前后比较 PR 与审核列表，不一致即不批准。`review_evidence` 生成规范化的审核证据。
- `tools/preview_catalog.py` 的 `assemble`：为每个收录 PR 写入 `review.json`；快照失败时不写入，等同于未批准。
- `tools/reconcile_previews.py` 的 `reconcile` 与 `tools/stage_preview.py` 的 `stage`：外部 PR（头仓库与基础仓库不同）只有在批准为真时才暂存。
- `preview_shell/shell.js` 的 `refreshReview`、`validLiveProof`、`showLiveReview`、`navigate`：每 15 秒复核 GitHub 审核列表、PR 与 `main`；快照超过 15 分钟即失效；预览内容以 `srcdoc` 放入 `sandbox="allow-scripts"` 的 iframe，并带有 `connect-src 'none'` 的 CSP。
- `preview_shell/index.html`：声明栏显示「尚未合并」「未经人工审查」「非官方、非商业同人整理，与 HoYoverse 无关联」；页面自身带 `frame-src 'none'` 的 CSP。
- `preview_shell/frame.js`：预览内脚本的桥接代码，由可信外壳注入。

已有测试（均通过）：
- `tools.test_preview_review` 共 7 项，包括 `test_current_authorized_review`、`test_stale_self_bot_or_unauthorized_reviews_do_not_approve`、`test_revoked_or_new_change_request_blocks`、`test_snapshot_detects_changed_pr_or_review_list`、`test_permission_failure_fails_closed`。
- `tools.test_preview_catalog.test_review_service_failure_leaves_preview_without_approval`
- `tools.test_stage_preview.test_external_pr_requires_current_authorized_approval`、`test_external_approval_revoked_during_conversion_leaves_no_output`
- `tools.test_verify_preview_publication.test_revoked_external_approval_and_stale_metadata_fail_closed`
- `tools/test_preview_browser.mjs`（本地 Microsoft Edge）五种模式均通过：默认、`--external`、`--transient-object`、`--service`、`--service --service-initial-failure`。覆盖内容包括：沙箱渲染；尝试从 PR 内容改写父页面声明失败；网络请求与 frame 导航被 CSP 阻止；批准显示；撤销后恢复为「未经人工审查」；外部 PR 撤销后隐藏；快照过期后隐藏。

未验证（需要真实 Pages、真实审核事件或外部条件）：
- 真实 Pages 上的声明防篡改，以及 PR 页面无法伪造批准状态。本地测试使用的是本机 Edge 与模拟服务器。
- 真实的审批、撤销和新提交事件。需要非作者、具备权限的审核者，并由另一位协作者完成最终人工审查（#42）。
- 同源隔离：预览外壳与正式站同属 `https://ganmayou2333.github.io` 源，仅路径不同。沙箱 iframe（opaque origin）隔离的是 PR 内容，但外壳本身与正式站共享源级浏览器状态（如 localStorage）。这一点未在真实 Pages 上验证。
- 浏览器匿名 GitHub API 限流，见第四节第 2 项。

### 验收 4：覆盖外部 PR 的安全边界，并记录配置、测试和恢复方法

**判定：工作流、可信工具、文档与本地测试已具备；外部 fork 的 v2 端到端、撤销、恢复演练未完成（阻塞：#41 关联为空，#40 未部署）。**

已有实现：
- `.github/workflows/wiki-trusted-data.yml`：`pull_request_target`。基线代码来自 `base.sha` 并校验 `GITHUB_SHA`；PR 仅作为数据检出（`allow-unsafe-pr-checkout`）；检查前后两次复核 PR 状态与 `main` SHA；用 `python3 -I` 运行基线脚本；权限仅 `contents: read` 与 `pull-requests: read`；不使用发布凭据；上传收据与未发布的预览工件。
- `tools/trusted_quality.py` 的 `inspect_tree`、`check`：拒绝符号链接和特殊文件，拒绝扫描器会跳过的目录。
- `tools/trusted_preview_build.py` 的 `build`：使用可信代码，仅读取 PR 的 Markdown，不使用令牌，不运行 PR 脚本。
- `tools/trusted_receipt.py` 的 `validate_receipt`：v2 收据绑定 PR 号、头与基础 SHA、运行与尝试次数、`workflow_sha`。`tools/trusted_preview_artifact.py` 的 `select_trusted_preview` 与 `tools/trusted_preview_fetch.py` 提供取件与校验原型。
- `tools/stage_preview.py` 的 `download_artifact`、`unwrap_artifact`：流式下载、字节上限、只接受单个普通成员。
- `.github/workflows/wiki-quality.yml`：PR 构建使用 `contents: read` 和 `actions: read`，上传未发布的预览输入。
- 文档：`docs/preview-operations.md`（配置、凭据、故障、「公开前仍需完成」）与 `docs/templates/preview-pages-workflow.yml`（模板，未安装）。

已有测试（均通过）：
- `tools.test_trusted_quality`：`test_rejects_symlink_when_supported`、`test_missing_or_linked_source_is_rejected`、`test_rejects_builder_visible_directories_skipped_by_scanners` 等。
- `tools.test_trusted_workflow_guard`：2 项。
- `tools.test_trusted_preview_build`：`test_build_uses_trusted_code_and_only_pr_markdown`、`test_rejects_symlinked_markdown`、`test_failed_builder_leaves_no_artifact` 等。
- `tools.test_trusted_receipt`、`tools.test_trusted_preview_artifact`、`tools.test_trusted_preview_fetch`、`tools.test_stage_preview`。

真实运行证据（来自 E11–E14，本次未重新查询）：
- 可信工作流已进入默认分支，共 14 次真实 `pull_request_target` 运行，`pull_requests` 全部为空。
- 内部 PR #55 的 v2 收据与可信预览工件由真实运行产生（E12/E13），但未被生产代码消费。
- 外部 fork PR #48 只有 v1 收据（E14），v1 不能作为 v2 绑定证据。

未验证（需要外部条件）：
- 外部 fork 的 v2 端到端（收据、工件、发布前复核、发布）。需要真实外部 PR 且 GitHub 返回正确的 `pull_requests` 关联（#41）。
- 撤销、新提交、关闭、合并等真实事件。当前没有开放的 PR。
- 恢复方法的演练（例如把预览站回滚为占位页、切换 Pages 来源）。文档已写明方法，但未演练。
- `SOURCE_READ_TOKEN` 的创建与最小权限验证，需要维护者完成。

## 四、本次发现的问题

### 已修复（代码可确定，有回归测试）

1. **单个 PR 暂存失败会阻断全部预览刷新。**
   - 位置：`tools/reconcile_previews.py` 的 `reconcile`。
   - 原因：`stage()` 抛出的 `InvalidPreviewArtifact` 没有被捕获，因此任一 PR 的暂存失败都会中止整次重建。`trusted_check` 失败则已是逐 PR 跳过，二者处理不一致。
   - 典型触发（按代码推导，未在真实 GitHub 复现）：`wiki-quality.yml` 的预览输入 artifact 设置了 `retention-days: 7`。一个开放的 PR 若七天内没有新提交，其产物会过期或被删除，`select_artifact` 拒绝该产物，此后每次定时重建都会失败，其他 PR 的预览也无法刷新。
   - 修复：捕获 `InvalidPreviewArtifact` 后仅省略该 PR（fail closed）。API 与 I/O 异常（`subprocess.SubprocessError`、`OSError` 等）不被捕获，仍会终止整次更新且不产生输出。
   - 测试：`tools/test_reconcile_previews.py` 新增 `test_one_unstageable_pr_does_not_block_other_previews`（修复前为 ERROR，修复后通过）与 `test_staging_api_failure_still_aborts_without_output`（修复前后均通过）。
   - 文档：`docs/preview-operations.md` 中「API 故障或格式错误仍会终止整次更新」一句已改为区分单 PR 省略与整次中止。

### 未改代码，需要维护者决策或线上验证

2. **浏览器匿名 GitHub API 限流（重要）。**
   - 位置：`preview_shell/shell.js` 的 `verify`（`setInterval(verifyAndLoad, 90000)`）与 `refreshReview`（`setInterval(refreshReview, 15000)`）。
   - 按代码估算：`verify` 每次约发出 7 个 api.github.com 请求（PR、`main`、运行、工作流、可信运行，以及两个 `latestRun` 分页）；已验证时 `refreshReview` 每次约发出 3 个（审核列表、PR、`main`）。合计约 17 次/分钟。
   - GitHub 文档中匿名请求限额为每 IP 每小时 60 次（本次未实测）。限额耗尽后 `verify` 失败进入 `fail`，内部与外部 PR 的预览都会被隐藏，直到限额恢复。
   - `docs/preview-operations.md` 已提示「可能受限流影响」，但未说明量级。任何客户端轮询频率都难以在 60 次/小时内完成 7 次请求的复核。修复需要设计决策（例如改用带凭据的服务端 `tools/preview_review_server.py`，或改为发布端快照加低频客户端检查），因此未改代码。

3. **外部 PR 撤销批准后的呈现（需决策）。**
   - issue 要求撤销后「恢复未经人工审查状态」。当前实现对外部 PR 撤销或批准过期时直接隐藏预览（`shell.js` 约第 106、116、265–266 行，`--external` 浏览器测试亦如此断言），且撤销时显示的文字是「无法验证当前提交或检查结果」，并不准确。
   - 同时 `reconcile` 与 `stage` 只暂存已批准的外部 PR，因此「未经人工审查」状态当前只会出现在内部 PR 上。若希望外部 PR 通过安全检查后即可未经审查展示，需要同时修改暂存规则与前端，属于产品决策。

4. **外部 PR 准入比 issue 更严格（需确认）。**
   - issue 写的是「先经过安全检查或维护者批准」。当前实现要求可信数据检查通过，并且有当前的维护者批准。这是保守方向，但应由维护者确认。

5. **模板中的令牌暴露面（残余风险）。**
   - `docs/templates/preview-pages-workflow.yml` 的 `assemble` 任务在 `reconcile_previews` 步骤的环境中持有 `SOURCE_READ_TOKEN`，同一步骤会解析投稿者产出的 ZIP 与 JSON。解析并不执行 PR 内容，部署任务也只持有 `pages`/`id-token` 写权限，因此没有发布凭据暴露。但 #36 约束要求 PR 生成内容不在持有凭据的上下文中执行。需要在真实运行中确认该令牌只读，且解析路径不执行投稿内容。

6. **未改动、记录在案的行为。**
   - `shell.js` 第 65 行：每次审核检查开始时把标签重置为「未经人工审查」。检查期间会短暂显示未审查，这是有意的保守设计，未改。
   - `tools/preview_review.py` 中 `current_base_matches` 定义在 `if __name__ == "__main__"` 之后。不影响行为，仅为风格问题，未改。

## 五、测试记录（本次运行）

| 命令 | 结果 |
|---|---|
| `python -X utf8 -m unittest tools.test_wiki_search tools.test_quality_gate tools.test_check_quality tools.test_verify_links tools.test_preview_review tools.test_preview_review_server tools.test_preview_artifact tools.test_package_preview tools.test_preview_bundle tools.test_stage_preview tools.test_trusted_quality tools.test_trusted_workflow_guard tools.test_trusted_preview_build tools.test_trusted_preview_artifact tools.test_trusted_preview_fetch tools.test_trusted_receipt tools.test_preview_catalog tools.test_reconcile_previews tools.test_preview_release tools.test_verify_preview_publication tools.test_artifact_retry_policy tools.test_preview_roundtrip_workflow` | 修复后：`Ran 150 tests`，`OK`。 |
| `python -X utf8 -m unittest tools.test_reconcile_previews -v`（修复前，仅加入新用例） | `test_one_unstageable_pr_does_not_block_other_previews` 为 ERROR，确认缺陷。 |
| `python -X utf8 -m unittest tools.test_reconcile_previews -v`（修复后） | 15 项全部 OK。 |
| `node --check preview_shell/shell.js` 与 `node --check preview_shell/frame.js` | 均通过。 |
| `WIKI_BROWSER="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" node tools/test_preview_browser.mjs`，以及 `--external`、`--transient-object`、`--service`、`--service --service-initial-failure` | 五种模式均输出 `PASS`。本地 Edge，非 Pages。 |
| `tools/test_preview_wiki.mjs` | 未运行。需要完整 Wiki 构建，CI 仅在 PR 事件中运行。 |

## 六、恢复方法

配置、部署、故障处理与回滚的说明见 `docs/preview-operations.md`，包括「公开前仍需完成」与占位页回滚。本次未演练任何恢复步骤。

## 七、结论与阻塞项

- **四项验收均未完全完成。** 可以声称：相关代码与单元、浏览器本地测试已合并；本次修复了单 PR 暂存失败阻断全部刷新的缺陷。不可以声称：公开预览已上线、多 PR 并存已实测、线上审批与撤销已验证、外部 fork 端到端已完成。
- 阻塞项（需要外部条件）：
  1. 维护者把预览仓库 Pages 来源切换为 GitHub Actions，并安装 `docs/templates/preview-pages-workflow.yml`（#40）。
  2. 维护者创建最小权限只读的 `SOURCE_READ_TOKEN`，并核验其权限（#40）。
  3. GitHub 为 PR 运行返回正确的 `pull_requests` 关联，或确立替代的绑定设计（#41）。
  4. 真实开放的内部与外部 PR，用于多 PR 并存、审批、撤销、新提交、关闭与合并的线上观察。
  5. 非作者、具备权限的独立审核者，以及最终人工审查（#42）。
  6. 第四节第 2、3、4 项的设计决策。
  7. 真实 Pages 上的同源隔离与声明防篡改实测。
