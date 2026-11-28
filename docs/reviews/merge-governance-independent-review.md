# 合并治理与独立审查记录 · issue #42

| 项 | 值 |
|---|---|
| 环节 | 合并治理记录（只读取证 + 模板） |
| 关联 | issue #42（本单）；#31（自动质量闸门）；#36、#40、#41；PR #37 |
| 复核仓库 | `ganmayou2333/hsr-knowledge-base` |
| 复核分支 | `main`（远端 SHA `f178269621692a1b3975b13308369d134c2717ca`，2026-11-28 GET 时） |
| 取证方式 | 仅 `gh api` GET、`gh pr view` / `gh pr checks` 只读调用；未 POST/PUT/PATCH/DELETE，未修改任何 GitHub 设置 |
| 取证时间 | 2026-11-28（GitHub 状态会变化，后续使用须重新查询） |

> **本文件不是授权，也不是规则已生效的证明。** 文中「当前事实」均为查询时的快照。是否允许合并，依据用户的明确指示，不能以 issue #42 或本文件代替授权。

---

## 0. 结论摘要

| 项 | 状态 | 依据 |
|---|---|---|
| 分支保护（`main`）已配置 | **已配置，API 可复核** | §1.1 |
| 必需状态检查 `Build and check` | **已配置**（GitHub Actions app 15368） | §1.1 |
| 必需人工批准数 | **0**（API 不强制人工批准） | §1.1、§3 |
| 仓库 ruleset | **无**（列表为空） | §1.2 |
| 非作者独立人工审查（最终提交） | **未完成**（当前批次无独立审查记录） | §4、§5 |
| 邀请协作者 / 安排审查人 | **blocked**（GitHub 协作设置，本次不做） | §5 |
| 修改 ruleset / 分支保护 | **blocked**（GitHub 设置，本次不做） | §5 |
| 违规合并被阻断的实际效果 | **未验证**（未做违规合并实验，不声称已生效） | §5 |

---

## 1. 当前事实（只读 GET 原样记录）

查询时间：2026-11-28。以下字段为 API 返回值的摘录，未作推断补充。

### 1.1 `main` 分支保护

命令：`gh api repos/ganmayou2333/hsr-knowledge-base/branches/main/protection`

| 字段 | 返回值 |
|---|---|
| `required_status_checks.strict` | `false`（不要求分支与 base 保持同步） |
| `required_status_checks.contexts` | `["Build and check"]` |
| `required_status_checks.checks` | `[{"context":"Build and check","app_id":15368}]` |
| `required_pull_request_reviews.dismiss_stale_reviews` | `true`（新提交撤销过期批准） |
| `required_pull_request_reviews.require_code_owner_reviews` | `false` |
| `required_pull_request_reviews.require_last_push_approval` | `false` |
| `required_pull_request_reviews.required_approving_review_count` | `0` |
| `required_signatures.enabled` | `false` |
| `enforce_admins.enabled` | `true`（管理员同样受约束） |
| `required_linear_history.enabled` | `false` |
| `allow_force_pushes.enabled` | `false` |
| `allow_deletions.enabled` | `false` |
| `block_creations.enabled` | `false` |
| `required_conversation_resolution.enabled` | `false` |
| `lock_branch.enabled` | `false` |

`gh api repos/ganmayou2333/hsr-knowledge-base/branches/main` 返回 `protected: true`，`commit.sha = f178269621692a1b3975b13308369d134c2717ca`。

### 1.2 Ruleset

| 命令 | 返回值 |
|---|---|
| `gh api repos/ganmayou2333/hsr-knowledge-base/rulesets` | `[]` |
| `gh api repos/ganmayou2333/hsr-knowledge-base/rules/branches/main` | `[]` |

即：仓库级 ruleset 为空，`main` 当前生效的 ruleset 规则为空。治理规则只来自 §1.1 的分支保护。

### 1.3 协作者

命令：`gh api repos/ganmayou2333/hsr-knowledge-base/collaborators`

| 登录名 | admin | maintain | push | triage | pull |
|---|---|---|---|---|---|
| `ganmayou2333` | true | true | true | true | true |
| `Hikarifly` | false | false | true | true | true |

`Hikarifly` 的权限等级为 write（push）。**当前权限不能单独证明其在某次批准时具备权限**；批准时的权限需以当时的记录为准。

### 1.4 仓库与环境

| 命令 | 关键返回值 |
|---|---|
| `gh api repos/ganmayou2333/hsr-knowledge-base` | `default_branch: main`；`allow_auto_merge: false`；`delete_branch_on_merge: false`；`visibility: public`；`archived: false` |
| `gh api repos/ganmayou2333/hsr-knowledge-base/environments` | 仅 `github-pages`（`protected_branches: false`，`custom_branch_policies: true`） |

### 1.5 PR #37 与其批准（历史证据）

| 命令 | 返回值 |
|---|---|
| `gh pr view 37 --json ...` | `state: MERGED`；`mergedAt: 2026-11-20T20:03:33Z`；`mergedBy: Hikarifly`；`isDraft: false`；`headRefOid: f381cffa39fa0b08e3bea4bb1bb9c786262a3831`；`baseRefName: main` |
| `gh api repos/.../pulls/37/reviews` | 1 条：`user: Hikarifly`，`state: APPROVED`，`commit_id: f381cffa39fa0b08e3bea4bb1bb9c786262a3831`，`submitted_at: 2026-11-20T20:03:00Z`，正文长度 0 |
| `gh pr checks 37` | `Build and check  pass` |

**与 issue #42 正文的差异**：正文把 PR #37 描述为「保持草稿、批次完成后再合并」。查询结果显示 PR #37 **已于 2026-11-20 合并**，不是草稿。正文描述是旧状态，不能作为当前事实。

**批准的范围**：该批准只针对提交 `f381cffa…`，正文为空，不能覆盖后续提交，也不能证明规范、需求、数据和预览安全边界已逐项核验。

---

## 2. 必需检查

| 检查名 | 来源 | 说明 |
|---|---|---|
| `Build and check` | `.github/workflows/wiki-quality.yml`，job `quality`（name: `Build and check`） | 在 `main` 分支保护中列为必需状态检查（app 15368）。该工作流由 `pull_request` 等事件触发，检查内容由 PR 修改，**不能替代从可信目标分支运行的独立数据检查**。 |

注意：`strict: false` 表示 PR 不要求先与最新 `main` 同步；因此「检查通过」指的是该 PR 头提交上的运行结果。

---

## 3. 人工审批要求

| 要求 | 当前配置 | 说明 |
|---|---|---|
| GitHub 强制的必需批准数 | **0** | 分支保护不会因缺少人工批准而阻止合并。 |
| 新提交撤销过期批准 | 是（`dismiss_stale_reviews: true`） | 批准只对其提交有效。 |
| Code Owner 批准 | 否（`require_code_owner_reviews: false`） | 本次未核验 CODEOWNERS 文件是否存在；仅记录分支保护字段。 |
| 最后一次推送需他人批准 | 否 | — |
| 管理员受约束 | 是（`enforce_admins: true`） | — |

**治理要求（本仓库的内部要求，不等于 GitHub 强制项）**：Wiki 批次的最终提交需由**非作者、具备相应权限**的协作者做独立人工审查，并记录在 §4 的模板中。自动检查通过不等于独立审查通过。

在 GitHub 将必需批准数设为 ≥1 之前，§3 的人工批准**只是记录要求，不是合并门禁**。

---

## 4. 独立审查记录模板

每个待合并批次复制一份以下模板，填入实际内容。未填写的字段保持「未完成」，不得用推断补齐。

```markdown
### 独立审查记录 · <批次 / PR 编号>

| 字段 | 内容 |
|---|---|
| 审查人（GitHub 登录名） | |
| 是否非作者 | 是 / 否（作者：____） |
| 审查人当时权限（来源：collaborators 查询，附时间） | |
| 审查的提交哈希（完整 40 位） | |
| 审查范围（文件 / 目录） | |
| 检查项 · 规范（格式规范、数据来源、搬运红线、双链写法） | 通过 / 未通过 / 未审：____ |
| 检查项 · 需求（issue 验收项逐条） | 通过 / 未通过 / 未审：____ |
| 检查项 · 数据正确性（抽样复算、来源可复核） | 通过 / 未通过 / 未审：____ |
| 检查项 · 预览安全边界（不可信输入、沙箱、无令牌） | 通过 / 未通过 / 未审：____ |
| 检查项 · GitHub 检查（`Build and check` 对该提交的结论，附运行链接） | |
| 结论 | 批准 / 请求修改 / 不批准 |
| 意见处置记录（每条意见：处置方式、复验提交、复验结果） | |
| 遗留事项（未完成项及追踪 issue） | |
| GitHub 批准记录（review id、提交、时间） | |
| 证据链接 | |
```

**模板使用规则**

1. 审查人必须不是作者，且须是 GitHub 协作者或有相应权限的成员（以查询时的权限为准）。
2. 批准必须绑定到具体提交哈希；提交变化后批准失效，需重新审查。
3. 「请求修改」时，修改提交上线后须重新审查，并在本记录中追加复验结果。
4. 遗留事项不得因批准而消失，须写明追踪位置。

---

## 5. blocked 项（本次不做）

以下内容属于 GitHub 设置或协作安排，本次 issue #42 的本地工作不执行，列为 blocked，等待用户指示或具备权限的人员执行。

| # | 项目 | 类别 | 所需外部条件 | 说明 |
|---|---|---|---|---|
| B-1 | 邀请或安排另一位具备权限的协作者对最终提交做独立审查 | 协作者 / 人员安排 | 用户或仓库管理员决定审查人，并由其具备协作者权限 | 执行者不能替代独立审查。当前仅 `Hikarifly` 一位非作者协作者，其在 PR #37 上的批准正文为空、针对旧提交，不能覆盖当前批次。 |
| B-2 | 修改 `main` 分支保护（例如将必需批准数从 0 调为 ≥1）或新建 ruleset | GitHub 设置 | 仓库管理员在 GitHub 设置中修改，并由用户确认是否要求人工批准 | 当前必需批准数为 0，是否恢复要求须由用户决定。 |
| B-3 | 验证违规合并是否被实际阻断 | 实验 | 需要有权限的人在可控条件下尝试，且不能对正式分支造成影响 | 本次不做。在验证之前，不声称「未满足检查或批准即无法合并」已生效。 |
| B-4 | 将 `Build and check` 之外的必需检查（例如可信数据检查）加入分支保护 | GitHub 设置 | 用户决定检查范围，并由管理员修改分支保护 | 当前分支保护只列 `Build and check`。 |

**不声称已生效的规则**：本文件未核验任何 ruleset；`rules/branches/main` 为空；分支保护的实际阻断效果未经实验验证。

---

## 6. 待办与追踪

| 事项 | 状态 | 追踪 |
|---|---|---|
| 最终提交的非作者独立审查 | 未完成（blocked B-1） | issue #42 保持开放 |
| 分支保护 / ruleset 调整 | 未做（blocked B-2） | issue #42 |
| 违规合并阻断实验 | 未做（blocked B-3） | issue #42 |
| #36 / #40 / #41 外部预览与可信检查联调 | 未完成（见 `docs/evidence/preview-status-2026-11-28.md`） | 对应 issue |

---

## 7. 复核命令清单

以下命令均为只读 GET 或 `gh pr view` / `gh pr checks`，可复跑：

```text
gh api repos/ganmayou2333/hsr-knowledge-base/branches/main/protection
gh api repos/ganmayou2333/hsr-knowledge-base/rulesets
gh api repos/ganmayou2333/hsr-knowledge-base/rules/branches/main
gh api repos/ganmayou2333/hsr-knowledge-base/collaborators
gh api repos/ganmayou2333/hsr-knowledge-base/branches/main
gh api repos/ganmayou2333/hsr-knowledge-base/environments
gh api repos/ganmayou2333/hsr-knowledge-base/pulls/37/reviews
gh pr view 37 -R ganmayou2333/hsr-knowledge-base --json state,mergedAt,mergedBy,headRefOid,isDraft
gh pr checks 37 -R ganmayou2333/hsr-knowledge-base
```

相关说明：`数据来源.md` 搬运红线第 5 条（旧版 / 测试版委托文本不入库）适用于本仓库的所有记录；本文件未引用任何旧版委托正文。
