# 可信数据检查：验收对照（issue #41）

本文逐条对照 [#41](https://github.com/ganmayou2333/hsr-knowledge-base/issues/41) 的工作项与验收项，标注每项已有的证据。范围为本地核验（分支 `issue/41`，基线 `origin/main` `f17826962`）以及只读 GitHub 查询。本次没有推送分支、没有创建或合并 PR、没有评论或关闭 issue，也没有修改任何 GitHub 设置。

凡标注“待真实 PR 联调”的项目，都需要推送分支并开启新 PR，本次不做。这类项目不能仅凭本文或本地测试判为完成。

## 1. 本次改动与核验

- 审查 `.github/workflows/wiki-trusted-data.yml` 的信任边界（见第 3 节）。结论：未发现可由代码确定的缺陷，工作流本身无需修改。
- 新增静态策略测试 `test_workflow_trust_boundary_policy`（`tools/test_trusted_workflow_guard.py`）。它固定以下不变量：仅由 `pull_request_target` 在 `main` 上触发；顶层权限只能是 `contents: read` 与 `pull-requests: read`；不出现写权限、`id-token`、`secrets.`、`always()`、`continue-on-error`；`uses:` 仅限两个已审查的动作；检出均不保留凭据；PR 内容只以 `input` 作为数据参数出现；所有 Python 调用都是 `python3 -I` 并指向可信检出；上传收据与预览的步骤位于全部检查步骤之后。
- 突变检验：临时把触发器、`always()`、`secrets.` 加入工作流后，该测试分别失败；工作流文件已还原，改动已撤销。
- 只读 GitHub 查询（`gh pr view 62`、`gh pr checks 62`、`gh issue view 41 --comments`、`gh api` GET 读取 `actions/checkout` v7 的 `action.yml`）用于核对已有证据，不代替真实联调。
- 未修改任何功能代码。下文第 3 节列出的若干项是需要维护者决定的策略问题，本次未擅自改动。

## 2. 测试命令与结果

以下命令取自 `.github/workflows/wiki-quality.yml`，在本 worktree 中实际运行。

| 命令 | 结果 |
| --- | --- |
| `python -m unittest tools.test_trusted_quality tools.test_trusted_workflow_guard tools.test_trusted_preview_build tools.test_trusted_preview_artifact tools.test_trusted_preview_fetch tools.test_trusted_receipt tools.test_preview_roundtrip_workflow` | 修改前 44 项通过；加入策略测试后 45 项 OK（`Ran 45 tests ... OK`） |
| `python -m unittest` 中 `wiki-quality.yml` 列出的全部 `tools.test_*` 模块（含 `test_reconcile_previews`、`test_stage_preview`、`test_preview_catalog`、`test_preview_release`、`test_verify_preview_publication`、`test_artifact_retry_policy` 等） | 147 项 OK（`Ran 147 tests ... OK`，含新策略测试） |
| `python -m unittest discover -s tests -p test_audit_mirror_entities.py`、`test_mirror_reader_notices.py`、`test_compare_enemy_inventory.py` | 1、10、3 项 OK |
| `python -m unittest tools.test_enemy_index tools.test_rarity_index tools.test_timeline_dates` | 初次运行因未构建 Wiki 失败（`test_enemy_index` 需要 `wiki/build_wiki.py` 先生成页面，属于环境顺序问题）；执行 `python wiki/build_wiki.py`（退出码 0，首页统计 6704 篇）后 6 项 OK；`tools.test_preview_roundtrip_workflow` 2 项 OK |
| `python tools/check_quality.py` | 退出码 0；数据区链接现存 0、基线 0、新增 0；字段异常合计 0 |
| `python tools/verify_site.py`、`python tools/verify_docs.py` | 两者 `RESULT: PASS`，退出码 0 |
| 浏览器测试（`tools/test_wiki_browser.mjs`、`test_preview_browser.mjs` 各模式、`test_preview_wiki.mjs`）及 `node --check` | 未运行。CI 中依赖 `WIKI_BROWSER=/usr/bin/google-chrome`，本机 Windows worktree 未配置；这些测试与可信检查路径无直接关系 |

文件计数：本机主仓库工作区 `data/zh_cn` 为 6,872 个 `.md`（含 168 个本机保留的来源受限文件）；本 worktree 入库为 6,704 个，与 `build_wiki.py` 首页统计一致。本 worktree 不含 `data/*/quest/剧情文本/`，本次未复制、生成或提交这些文件。

## 3. 安全边界审查（wiki-trusted-data.yml）

| 检查点 | 结论 | 依据 |
| --- | --- | --- |
| 不执行 PR 代码 | 符合 | PR 检出只通过 `path: input` 进入工作区；唯一执行的是可信检出中的 `trusted/tools/*.py`，并以 `python3 -I` 运行。`input` 只作为参数传入。策略测试禁止其他对 `input` 的引用与包管理器、解释器调用。 |
| PR 数据只作为数据 | 符合 | `trusted_quality.py` 只扫描 Markdown 与字段，`trusted_preview_build.py` 只复制 `data/zh_cn` 下的 `.md`，并拒绝符号链接、特殊文件与被扫描器跳过的目录名（`test_rejects_builder_visible_directories_skipped_by_scanners`）。 |
| 不暴露发布凭据 | 符合（本地与静态） | 顶层权限只有只读；所有检出 `persist-credentials: false`；工作流无 `secrets.`；`trusted_preview_build.py` 的子进程环境只传 `PATH`、`SystemRoot`、`TEMP`、`TMP`，不透传 `GH_TOKEN`。真实 fork 运行的凭据范围仍需在外部 PR 联调中确认。 |
| 产物与 PR 号、头提交、目标提交、运行 attempt 绑定 | 本地符合 | 收据与预览工件名含 PR 号、运行号与 attempt；收据 v2 含 `head`、`base`、仓库 ID、`run`、`attempt`、`workflow_sha`；`select_trusted_preview` 要求工件属于同一运行、同一 head；工件关联不依赖 `run.pull_requests`（已用 grep 核对可信路径：`trusted_receipt.py`、`trusted_preview_artifact.py`、`trusted_preview_fetch.py` 不读取该字段）。 |
| 发布前重新验证 | 尚未接入 | 取件组件 `trusted_preview_fetch.download_trusted_preview` 在下载前后重新核对；但生产代码尚未调用可信取件、关联或收据模块（见 `docs/preview-operations.md` 2026-11-28 状态），发布消费者不存在。 |
| 过程中 main 变化 | 符合（静态） | 检查前后两次比对实时 `branches/main` 与事件目标 SHA，并核对 PR 的 `state`、`headRefOid`、`baseRefOid`。该核对由 `test_live_main_guards_reject_moved_base_and_api_failure` 执行真实 shell 片段验证。 |
| 失败时不产生收据或预览 | 符合（静态） | 所有检查步骤未设 `continue-on-error`，且上传步骤均无 `always()`；`test_workflow_trust_boundary_policy` 固定该顺序。 |

运维层面需要决定、但本次不擅自改动的事项：

1. 动作引用为标签 `@v7`，未固定到提交 SHA。这是供应链策略问题；改为 SHA 固定会改变 CI 行为，需要维护者决定。
2. 工作流没有 `concurrency` 分组，同一 PR 的多次运行可以并存。结果已绑定头提交与运行 attempt，因此这不是安全缺陷，但会增加运行量。
3. `tools/stage_preview.py` 的 `download_artifact` 未比较下载字节数与工件元数据 `size_in_bytes`，可信取件路径也沿用它。GitHub 是否保证二者相等，本地无法核实，本次不增加该比较，留待真实工件数据确认。
4. `reconcile_previews.py`、`preview_catalog.py`、`stage_preview.py` 仍读取 `run.pull_requests` 进行普通构建产物的 PR 归属。这些路径对空关联采取跳过或拒绝；其行为已由 `test_reconcile_previews` 等覆盖，但真实外部 fork 的运行仍须验证。
5. `trusted_preview_artifact.select_trusted_preview` 对同一 head 的所有运行采取保守的全局阻断，可能暂时排除其他合格 PR（模块注释已说明）。
6. 可信取件路径中外部 PR 的审批检查位于 `trusted_preview_fetch.download_trusted_preview` 的 `metadata()` 内，本地没有以审批缺失为目标的专门测试名；这一点需要在真实外部 PR 联调中确认，或补充针对性测试。

## 4. 验收对照

图例：**本地**指本 worktree 的测试或静态检查；**内部真实**指 main 上已有的真实运行；**待真实 PR 联调**指需要推送分支、开 PR 才能验证。

### 4.1 工作项

| 编号 | 工作项 | 证据 | 状态 |
| --- | --- | --- | --- |
| W1 | 在可信目标分支启用独立检查，只用可信代码扫描 PR 数据 | `wiki-trusted-data.yml` 已在 main；`pull_request_target` 真实运行共 14 次，其中 6 次为 fork 头（`docs/preview-operations.md` 与 issue 评论 2026-11-28 记录）；PR #62 检查 `Check PR data with base-branch tools` 通过，run `46128764902`（只读 `gh pr checks 62`）。本地：策略测试与扫描器测试通过。 | 已有内部真实证据与本地证据 |
| W2 | 暂存、目录组装与发布前复核 | `stage_preview`、`preview_release`、`verify_preview_publication` 相关单测通过；生产消费者未接入 | 阻塞：需接入发布消费者，并由 #40 跟踪；真实联调待定 |
| W3 | 外部 PR 权限与审批要求 | 本地：`test_review_and_pin_are_required`（审查与固定基线参数的要求）、`test_receipt_identity_and_pr_state_are_rechecked`；外部审批检查的代码路径存在（见第 3 节第 6 项），但没有以审批缺失为目标的专门测试。真实外部 PR 未验证。 | 待真实 PR 联调 |
| W4 | 失败和运行中检查 | 本地：`test_newer_same_head_run_blocks_even_without_pr_association`、`test_rerun_duplicate_and_incomplete_run_lists_fail_closed`；`select_trusted_preview` 对非 completed 运行拒绝 | 本地已覆盖；真实运行待 PR 联调 |
| W5 | 新提交 | 本地：`test_rejects_stale_pr_and_other_workflow_runs`（陈旧 PR 与其他工作流运行被拒绝）。真实新提交未验证。 | 待真实 PR 联调 |
| W6 | 重跑 | 本地：`test_old_successful_rerun_does_not_hide_newer_failed_run`。真实 `re-run` 未验证。 | 待真实 PR 联调 |
| W7 | 目标分支变化 | 本地：`test_live_main_guards_reject_moved_base_and_api_failure`；`test_receipt_identity_and_pr_state_are_rechecked`。真实 main 移动未验证。 | 待真实 PR 联调 |
| W8 | 关闭 PR | 本地：`test_rejects_stale_pr_and_other_workflow_runs`、`test_same_repository_receipt_is_accepted_only_while_open`（`state != open` 拒绝）。`docs/preview-operations.md` 记录的 PR #55 “关闭”结论仅为内存模拟，不是真实关闭后的授权。 | 待真实 PR 联调 |
| W9 | 不执行外部 PR 脚本或依赖，不暴露发布凭据 | 策略测试；`test_build_uses_trusted_code_and_only_pr_markdown`（构建器未执行 PR 脚本、令牌未透传）。真实 fork 运行的凭据范围未在外部 PR 上验证。 | 本地与静态已覆盖；真实外部 PR 待联调 |

### 4.2 issue 验收项

| 编号 | 验收项 | 证据 | 状态 |
| --- | --- | --- | --- |
| A1 | 留存内部及外部 PR 的真实运行、产物和判定证据；当前版本的合格检查才能放行 | 内部：PR #62 检查通过（run `46128764902`）；PR #55 运行 `46099524983` 产出 v2 收据 `15244971658` 与预览工件 `15245180923`（见 `docs/preview-operations.md`，本次未重新下载核验）。外部：PR #48 的历史 v1 收据（运行 `44866284478`，工件 `14691489753`，到期时间 2026-11-28 04:28:44 UTC，本次未复核当前是否仍可下载）只能证明局部字段匹配，不能授权预览。当前版本的外部 v2 真实运行尚未产生。 | 部分完成：内部证据已有；外部当前版本待 PR 联调 |
| A2 | 失效、失败、未完成、重跑和 API 不可用时保守处理，旧成功结果不被错误沿用 | 本地：收据拒绝、运行列表一致性、分页缺失、重跑与失败运行、live main API 失败（`test_live_main_guards_reject_moved_base_and_api_failure`）等测试全部通过。真实 API 故障与重跑未验证。 | 本地已覆盖；真实场景待联调 |
| A3 | 部署流程在发布前重新验证绑定；测试与运维说明覆盖权限和信任边界 | 测试：策略测试与上表各测试。运维说明：第 5 节。发布前重新验证：取件组件具备，但发布消费者未接入。 | 部分完成：发布接入阻塞，由 #40 跟踪 |
| C1 | 不可伪造的 PR 号、head、base 与运行 attempt 绑定，覆盖 GitHub 返回空关联的情况；不依赖相同 SHA、分支名或工作流名 | 本地：可信路径不读取 `run.pull_requests`；收据、工件名与 `select_trusted_preview` 共同绑定。真实情况：`docs/preview-operations.md` 与 issue 记录的 14 次真实 `pull_request_target` 运行 `pull_requests` 均为空。 | 本地已实现；外部 fork 的真实绑定待 PR 联调 |
| C2 | 对无法安全绑定的外部 PR 限定影响范围；API 故障不误发布旧结果；其他合格 PR 仍可刷新 | 本地：`test_reconcile_previews`（空关联跳过、其余 PR 继续）、`test_trusted_preview_artifact`（同 head 保守阻断）。模块注释注明保守阻断可能排除合格 PR。真实外部 PR 未验证。 | 本地已覆盖；真实联调待定 |
| C3 | 使用真实 fork 的 `pull_request` 与 `pull_request_target` 运行，端到端验证绑定、撤销和异常处理，并补充测试与运维说明 | 历史真实探测（`docs/preview-operations.md` 记录）：`pull_request` 探测 PR #44/#45/#48 运行成功但关联为空；可信 `pull_request_target` 运行 `44810577529` 成功；PR #48 的 v1 收据局部校验通过。端到端的发布、撤销、API 故障与重跑未完成。 | 待真实 PR 联调（需推送分支并开 PR，本次不做）；发布部分阻塞于 #40 |

## 5. 待真实 PR 联调清单（本次不做）

以下场景需要推送测试分支、开启内部及 fork 的 PR，并保存运行与工件证据。每项都应记录 PR 号、头提交、目标提交、运行号、attempt、工件 ID 与判定结论。

内部 PR：

1. 首次运行的 v2 收据与预览工件，并按 `trusted_preview_fetch` 的元数据重新核验（A1）。
2. 新提交后，旧运行的收据不能授权新头（W5）。
3. 手动重跑后，旧成功结果不能掩盖较新的失败或运行中状态（W4、W6）。
4. 关闭 PR 后，取件或关联被拒绝（W8）。
5. 在运行期间移动 `main`，检查失败或结果被拒绝（W7）。

外部 fork PR：

1. 无批准时，取件与发布前复核拒绝（W3）。
2. 批准后，当前版本运行的收据与工件绑定成功，并且 `pull_requests` 为空时仍能按运行 ID 与头仓库 ID 绑定（C1、C3）。
3. 新提交、重跑、运行中、失败、关闭以及 `main` 变化的场景同上（W4 至 W8）。
4. GitHub API 故障时不生成成功收据、不发布旧结果，其他合格 PR 仍可刷新（C2）。
5. 外部 PR 的运行中未观察到任何发布凭据或 PR 脚本执行（W9）。

## 6. 运维说明：权限与信任边界

- 触发与生效：工作流只由 `pull_request_target` 在 `main` 上触发。修改工作流定义须经 PR 合并到 `main` 后才会对后续 PR 生效；在 PR 分支中修改不会改变运行中的检查。
- 权限：`GITHUB_TOKEN` 仅有 `contents: read` 与 `pull-requests: read`，工作流不引用任何 `secrets`，不申请 `id-token`。检出不保留凭据。
- PR 内容：只作为数据。任何 PR 中的脚本、依赖与包管理器都不执行。扫描与构建只使用可信检出中的 `tools/` 与 `wiki/`。
- 产物：收据与预览工件名含 PR 号、运行号与 attempt，保留 7 天。预览工件是未发布的数据，不是已授权的页面。
- 失败与撤销：任一检查失败即停止，不上传收据或预览。关闭或合并 PR 后，`validate_receipt` 拒绝旧收据（`state != open`）。工件过期后不保证可下载。撤销已发布内容的清理流程尚未实现，属于 #40。
- 外部 PR 审批：本工作流不包含审批门。外部 PR 的审批由取件组件的审查快照检查（`snapshot`）承担，并在发布前复核。该行为需要在真实外部 PR 上验证。
- 动作版本：`actions/checkout@v7` 与 `actions/upload-artifact@v7` 为标签引用。`actions/checkout@v7` 的 `action.yml` 包含 `allow-unsafe-pr-checkout` 输入（只读核对），这是检出 fork 代码所必需的显式开关。是否固定 SHA 由维护者决定。
- 不得做的事：不得把真实发布凭据放入可信检查；不得让 PR 检出目录被可写进程修改；不得在 PR 分支中修改工作流并期望其生效。

## 7. 阻塞与依赖

- 发布消费者与部署接入：依赖 #40（Pages 发布）及发布层的最小权限凭据。
- 外部 fork 的 v2 端到端联调：需推送分支并开 PR，本次不做。
- 普通构建产物的可信来源：当前收据不能证明普通构建产物的来源（见 #41 进展说明）。
- 历史 v1 收据与到期工件：不能作为当前授权依据。
