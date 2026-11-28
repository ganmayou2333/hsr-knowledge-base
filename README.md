# 崩坏：星穹铁道 · 数据知识库（HSR）

> **语言 / Languages：** [简体中文 (zh-Hans)](README.md) · [繁體中文 (zh-Hant)](docs/README_zh-Hant.md) · [English (en)](docs/README_en.md) · [日本語 (ja)](docs/README_ja.md) · [한국어 (ko)](docs/README_ko.md)

基于 **Obsidian** 的《崩坏：星穹铁道》数据知识库，系统整理角色、光锥、物品、遗器、模拟宇宙、剧情文本、世界观等游戏数据与资料，页面间通过双链（wikilink）关联，支持结构化检索与快速跳转。除简体中文外，另提供英文 / 繁体中文 / 日文 / 韩文多语言镜像。

> 数据版本基线：4.7（4.7 内容收录：2026-11-11；本次实测 2026-11-15；含新角色 星神★阿哈（实体ID 1511）· 新光锥 2 张 · 新位面饰品 2 套 · 6 个版本活动 + 1 个赛季（入画奇航）· 3 个敌方。前版 4.6：2026-09-28 收录新角色真珠、新光锥献给明日的色彩、新遗器戏梦点星的伶人 / 贪噬禁果的异端，文档口径统一 2026-09-30）

---

## 内容结构

| 目录 | 内容 | 规模（详情文件） |
|---|---|---|
| `data/zh_cn/` | **简体中文基准库**（角色/光锥/物品/遗器/模拟宇宙/剧情/世界观/规则/货币战争/活动/关卡/音乐） | ≈6,704 |
| `character/` | 角色库（按 9 大命途归档，四级索引） | 94 |
| `lightcone/` | 光锥库（按命途归档，四级索引） | 172 |
| `items/` | 物品库（按用途分类，四级索引） | 3,829 |
| `relic/` | 遗器库（隧洞遗器 / 位面饰品） | 64 |
| `simulated/` | 模拟宇宙库（祝福 / 奇物 / 事件 / 区块 / 差分宇宙） | 1,793 |
| `quest/` | 剧情文本库（主线 / 同行 / 冒险任务） | 0 [1] |
| `worldview/` | 世界观库（星神 / 势力 / 地点 / 术语 / 人物关系） | 0 [1] |
| `货币战争/` | 货币战争库（独立自走棋玩法：玩法 / 角色 / 羁绊 / 装备 / 赛季） | 0 [1] |
| `rules/` | 规则库（通用战斗逻辑 / 状态优先级 / 异常特例） | 0 [1] |
| `events/` | 活动库（版本活动 / 常驻活动 / 复刻活动，v1.13 新增） | 12 |
| `enemies/` | 敌人库（普通 / 精英 / 首领 / 周本BOSS，v1.13 新增） | 180 |
| `stages/` | 关卡库（侵蚀隧洞 / 历战余响 / 凝滞虚影 / 材料关卡，v1.13 新增） | 2 |
| `音乐/` | 音乐库（专辑详情 + 曲目，v1.15 新增） | 20 |
| `data/en_us/` `data/zh_tw/` `data/ja_jp/` `data/ko_kr/` | 多语言镜像（**入库** 英文 5,722 / 繁体中文 5,715 / 日文 5,717 / 韩文 5,700；工作区全量 5,722 / 5,715 / 5,717 / 5,700；数字为干净工作树快照） | 各约 5,710 |
| `wiki/` | **静态 Wiki 站点**（模板 + 生成器；`pages/`、`data/`、`assets/icons/` 为生成物，不入库） | 6,704 页（=`data/zh_cn/` 入库全量；本机构建另含本机保留的来源受限页，见[指标说明](docs/metrics.md)） |
| `mcp/`（已迁出） | MCP 只读工具层**已抽出为独立项目**：[markdown-kb-mcp](https://github.com/ganmayou2333/markdown-kb-mcp)（profile 驱动、零依赖） | — |
| `docs/` | 文档（多语言 README / 数据来源 / 报告 / 提示词系统 / 待补充清单 / **[仓库结构](docs/仓库结构.md)**） | — |
| `scripts/` | 数据审计与生成脚本（`verify_fields` / `verify_links` / `gen_metrics` / `compare_srr_ids` 等） | — |
| `tools/` | 站点与发布校验（`verify_site` / `verify_docs` / `check_quality`）及可信预览工具链 | — |
| `tests/` | 脚本与校验的单元测试 | — |
| `compliance-assessment/` | 合规评估报告（2026-10-01，.md + .docx） | — |

> **2026-11-28 目录调整**：五个语言目录已迁入 `data/`（`data/zh_cn/`、`data/en_us/`、`data/zh_tw/`、`data/ja_jp/`、`data/ko_kr/`），双链与校验路径同步更新。
> 以上 `character/`~`stages/` 均位于 `data/zh_cn/` 下（`data/zh_cn/character/` 等）；`wiki/`、`docs/`、`scripts/`、`compliance-assessment/` 位于仓库根。索引层级统一为：主索引 → 分类 / 命途索引 → 评级索引（星级） → 详情。规模为详情文件数（不含索引与分组文件）。
> **目录规范 / 入库边界 / 清理规则**：见 **[docs/仓库结构.md](docs/仓库结构.md)**。
> **口径说明**：`data/zh_cn/` 合计行为 `data/zh_cn/` 下**全部 `.md` 文件数**（含索引，**干净工作树快照 2026-11-28 = 6,704**）；各分类行为**详情文件数**（= 含 `> 实体ID：` 元信息、且排除索引与分组文件，**实测 2026-11-28**），故两者不直接相加。`wiki/` 页数取决于构建时工作区，每个 `.md` 一页；干净检出与含忽略文件的本机快照不同，见[构建验证](docs/wiki-build.md)。
> **唯一真值表**：[docs/metrics.md](docs/metrics.md)（由 `python scripts/gen_metrics.py` 生成，含入库 / 工作区两套口径与全部命令）。`tools/verify_site.py` 的 `[16]` 项会校验本节数字与该表一致，改数字须重跑生成器。
> [1] `quest/` `worldview/` `货币战争/` `rules/` 为**文档型条目**（索引 / 规范 / 世界观叙述），不含 `> 实体ID：` 元信息，故按「详情文件」口径计为 **0**；其**实际文件数**依次为 5 / 17 / 7 / 5（含索引）。

---

## 使用与许可

> **© 米哈游版权所有。**《崩坏：星穹铁道》素材的权利归米哈游所有，其他内容的相关权利、利益均归各自所有者享有。
> 本库为**非官方**同人整理，与 HoYoverse / 米哈游**无任何关联**，未获官方授权或认可。

**许可证与素材来源**（本仓库许可证保持 AGPL-3.0 不变）

**许可分层**：本仓库同时承载三种来源、三套许可，**不得混标**（见 [ADR-0006](docs/adr/ADR-0006-版权合规与内容撤下.md)）。

| 内容 | 许可证 | 说明 |
|---|---|---|
| 本仓库自研代码、脚本、Wiki 生成器 | AGPL-3.0（见 [LICENSE](LICENSE)） | 维护者选择，非上游强制；本仓库脚本无一行取自 StarRailRes |
| 本仓库自撰的编排、注释与说明文字 | AGPL-3.0 | 不含游戏原始文本与第三方表达 |
| 取自 [StarRailRes](https://github.com/Mar-7th/StarRailRes) 的数据整理（模拟宇宙祝福 / 奇物 / 事件 / 区块、物品分类、角色技能、光锥叠影） | AGPL-3.0（上游约束） | 该部分**不得改授 MIT / Apache / CC 等更宽松许可** |
| 取自 B 站 BWIKI 的表达 | CC BY-NC-SA 4.0 | 履行 BY / NC / SA 三项义务；**不**并入本仓库 AGPL 授权 |
| 米游社官方 Wiki | 官方内容，词条声明「禁止转载」 | **仅提取事实性字段**，不整篇转载文字表达 |
| 游戏文本、素材与数据本身 | 版权归 HoYoverse（米哈游） | **不在本仓库授权范围内** |
| `wiki/` 站点图标 | AGPL-3.0（[Mar-7th/StarRailRes](https://github.com/Mar-7th/StarRailRes)） | 构建期拉取，**不入版本库**；**随站点产物对外发布**；版权归其原项目及原始权利人 |

- **「分发」的四层口径**（本仓库版权争议的根源，须逐层区分）：① **版本库**——不含任何图标与游戏美术；② **GitHub Pages 站点**——含 `icon/**` 图标，构成对外的素材传达；③ **PR 检查产物**（`wiki-preview-*.zip`，保留 7 天）——同样含图标，仅供检查、不对外发布，但仍是分发事实；④ **本地构建**——仅在本机。
- **许可证文本**：`LICENSE` 为 GNU AGPL **Version 3（2007-11-19）标准正文**，项目**未选择**「or any later version」，即 `AGPL-3.0-only`；标准正文不得改动，限缩声明写在 README / NOTICE。

- 本项目**免费、非商业**。**AGPL-3.0 的适用范围（重要）**：该许可**仅覆盖**本仓库的**代码、脚本与数据编排成果**；**游戏文本、素材与数据本身不在该授权范围内**，须另行遵守 HoYoverse 官方同人指引，**任何人不得据本仓库的 AGPL 授权再分发游戏素材**。
- **来源站声明**：米游社官方 Wiki 词条声明「**禁止转载**」，本库已据此**撤下**照搬自该站的任务描述与对话正文等文字表达，仅保留任务结构等事实性信息；B 站 BWIKI 内容按 **CC BY-NC-SA 4.0** 协议使用并标注来源。详见 [NOTICE.md](NOTICE.md) 与 [数据来源.md](数据来源.md)。
- **与上游的关系（依 AGPL 第 5 条末段「聚合体（aggregate）」）**：与独立作品同介质并置本身**不**使 AGPL 扩及独立部分；但**取自 StarRailRes 的表达性内容**（祝福 / 奇物 / 事件文本等）及其改编，再分发时须整份按 AGPL-3.0 授权，**不得改授更宽松许可**。本仓库自研代码与自撰编排本可另择许可，为单一许可证的简洁与合规成本考虑统一按 AGPL-3.0 发布。
- **为何不改授 CC BY-NC-SA 4.0**：CC 的 **NC（禁商用）/ SA** 属 AGPL 不允许的附加限制，两套强 copyleft 无法同时满足；且本仓库大量条目源自 StarRailRes 数据与 HoYoverse 官方文本，本就不是本仓库可以再授权的对象。详见 [许可 B 方案评估](docs/evidence/许可-B方案评估-2026-11-28.md)。
- 游戏素材与文本版权归 **HoYoverse（米哈游）**。图标**不入版本库**，但**随 Pages 站点与 PR 检查产物对外发布**（`icon/**`）；站点须附 AGPL-3.0 全文与 StarRailRes 版权声明。「仅作核验」为**规划中、尚未实施**（D10，构建脚本未变更，见 [wiki/README.md](wiki/README.md)）。
- 第三方来源与许可详情见 [NOTICE.md](NOTICE.md)。

---

## 校验与构建

在仓库根目录执行（字段校验需在 `data/zh_cn` 下运行）：

```bash
python scripts/verify_links.py                                   # 双链校验；数据区死链应为 0
cd data/zh_cn && python ../../scripts/verify_fields.py && cd ../..   # 字段校验；异常应为 0
python scripts/gen_metrics.py                                    # 重新生成规模真值表 docs/metrics.md
python wiki/build_wiki.py                                        # 生成静态 Wiki
python tools/check_quality.py                                    # 质量检查
python tools/verify_site.py                                      # 站点与文档数字回归
python tools/verify_docs.py                                      # 文档结构
```

规模数字以 [docs/metrics.md](docs/metrics.md) 为唯一真值，改数字前先重跑生成器。完整单元测试列表见 `.github/workflows/wiki-quality.yml`。

---

## 在线 Wiki

- 站点：https://ganmayou2333.github.io/hsr-knowledge-base/ （GitHub Pages 自动构建，push main 即更新）
- 本地预览：`python wiki/build_wiki.py` 后打开 `wiki/index.html`
- 说明：图标在构建时从 StarRailRes 拉取，**不入版本库**，但**随本站点产物对外发布**（`icon/**`）；「仅作核验」为**规划中、尚未实施**（D10，构建脚本未变更）。站点页脚须保留 AGPL-3.0、StarRailRes 署名与**源码入口**（AGPL §13）。无图标实体显示占位符。
- 干净检出构建、图标来源和复现限制：见[构建验证](docs/wiki-build.md)。

**构建说明**：Wiki 页面的图标在构建时从 [StarRailRes](https://github.com/Mar-7th/StarRailRes) 拉取，不提交到本仓库。**本站点即构建产物**，故产物必须附带 StarRailRes 的版权声明与 AGPL-3.0 许可证文本（AGPL §4 / §13）；页脚署名声明不等于许可证文本。

---

## 数据来源

详见 [数据来源.md](数据来源.md)：

- **hsr.nanoka.cc**：角色 / 光锥 / 物品 / 遗器基础数据与详情
- **米游社官方 Wiki**（bbs.mihoyo.com/sr/wiki）：角色百科、遗器来历与获取途径、模拟宇宙命途 / 星级 / 事件文本
- **官网**：官方资料
- **StarRailRes 开源仓库**（github.com/Mar-7th/StarRailRes）：模拟宇宙祝福 / 奇物 / 事件 / 区块 JSON 的**主数据源之一**（已入库，逐文件标注来源），并用于物品分类、角色技能、光锥叠影与图标引用；「仅作核验」为规划中、尚未落地（D10）

---

## 使用方式

1. 使用 **Obsidian** 打开本目录作为 vault。
2. 从各库主索引进入，沿「分类 / 命途 → 评级 → 详情」逐级浏览。
3. 角色文件内的材料 / 遗器 / 光锥引用均为双链，可直接点击跳转。双链以仓库根为基准，写作 `[[data/zh_cn/角色/…]]` 这样的完整路径。
4. 搜索可直接检索角色名 / 物品名 / 光锥名。

---

## 规范与文档

| 文档 | 说明 |
|---|---|
| [格式规范与要求.md](格式规范与要求.md) | 全库格式总纲（目录 / 命名 / 字段 / 双链 / 版本 v1.17） |
| [协作要求与行动准则.md](协作要求与行动准则.md) | 项目协作核心要求与行动准则 |
| [数据来源.md](数据来源.md) | 数据来源、覆盖范围与版权说明 |
| [遗器规则.md](遗器规则.md) | 遗器规则说明 |
| [docs/README.md](docs/README.md) | **文档总入口**：五区导航 + docs 全量索引（两跳可达） |
| [GLOSSARY.md](GLOSSARY.md) | 术语表（中英对照 + 一句定义 + 易混点） |
| [docs/adr/README.md](docs/adr/README.md) | ADR 索引与 `D-*` → ADR 全量映射（规模与覆盖情况见索引） |
| [docs/ROADMAP.md](docs/ROADMAP.md) | 长线计划：五条主线 + 里程碑 + 质量闸门（含主线 E「事实正确性」） |
| [SRR图包来源.md](SRR图包来源.md) | SRR 全量图包来源说明 |
| [update.md](update.md) | 历次更新日志 |
| [待办清单.md](待办清单.md) | 历史快照（2026-08-28，勿新增；现行台账见 docs/待补充清单.md） |
| [NOTICE.md](NOTICE.md) | **第三方来源与许可声明**（AGPL-3.0 与各数据源许可状态） |
| [wiki/README.md](wiki/README.md) | 静态 Wiki：本地预览与 GitHub Pages 启用 |
| [markdown-kb-mcp](https://github.com/ganmayou2333/markdown-kb-mcp) | **MCP 只读工具层**（已独立成仓：profile 驱动、零依赖、自带冒烟测试） |
| [docs/prompts/README.md](docs/prompts/README.md) | 提示词系统管理总纲 |
| [docs/multilang_index.md](docs/multilang_index.md) | 多语言数据索引（4 语言文件统计） |
| [docs/multilang_final_report.md](docs/multilang_final_report.md) | 多语言最终覆盖率报告 |

---

## 本库的原创性贡献

本库不是游戏内容的「纯搬运」，而是在官方公开数据之上做了系统性再创作：

- **四级索引体系**：主索引 → 分类 / 命途索引 → 评级索引 → 详情（含「空评级索引不建」等一致性规则）
- **双链交叉引用**：角色 ↔ 材料 / 遗器 / 光锥 / 剧情，全库双链校验（正式库死链 0）
- **术语与格式规范**：`格式规范与要求.md`（v1.17）定义目录、命名、元信息、模板、双链与 Token 规则
- **多语言对齐**：`zh_cn` 基准 + `en_us / zh_tw / ja_jp / ko_kr` 四语言镜像
- **剧情结构官方化**：以 BWiki pageid 链还原 4.6 主线 5 个子任务链
- **校验工具链**：`verify_fields`（字段）/ `verify_links`（双链）/ `verify_site`（站点回归，[1]–[16]）/ `verify_docs`（文档结构）/ `gen_metrics`（规模真值表 `docs/metrics.md`），以及静态 Wiki 生成器；页面数随构建输入变化。
- **可追溯来源**：每份详情文件头部标注数据来源、数据版本与实体ID

---

## 版权声明

> **© 米哈游版权所有。**《崩坏：星穹铁道》素材的权利归米哈游所有，其他内容的相关权利、利益均归各自所有者享有。
> 本库是非商业同人整理，与 HoYoverse / 米哈游无关联，未获官方授权或认可。

- 游戏名称、角色、美术资源及文本版权归 **HoYoverse（米哈游）** 所有，本仓库仅用于**非商业个人用途**，遵循各地区的官方同人/粉丝创作指引。
- **适用地区与指引版本（简体中文标注）**：

| 地区 | 官方指引 | 版本与发布日期 |
|---|---|---|
| 中国大陆 | 《崩坏：星穹铁道》同人衍生作品创作指引 | V1.0（2023-04-17）→ V2.0（2024-08-23）→ **V3.0（2025-07-15，现行）**<sup>[1]</sup> |
| 日本 | 《崩坏：星穹铁道》二次创作指南（miHoYo / COGNOSPHERE） | 现行版（2026-02-21 核验）<sup>[2]</sup> |
| 其他地区（中国大陆与日本以外） | 《Honkai: Star Rail Fan Creations Guide》 | V1.0（2023-04-22）→ **V2.0（2024-08-23，现行；官方明示不适用于中国大陆与日本）**<sup>[3]</sup> |

- 模拟宇宙数据主要取自 **StarRailRes**（github.com/Mar-7th/StarRailRes，**AGPL-3.0**）<sup>[4]</sup>；该部分数据整理受上游 AGPL-3.0 约束，本仓库整体据此采用 **GNU Affero General Public License v3.0（AGPL-3.0，未选择 "or any later version"，即 `AGPL-3.0-only`）**，详见 [LICENSE](LICENSE)。构建期引用图标本身不产生本仓库的许可义务，但**站点发布图标须随产物附许可文本**。
- 其余数据来源见 [数据来源.md](数据来源.md)。
- 所有 StarRailRes 克隆 / 快照目录（`StarRailRes_*`、`.srr/`）均由 `.gitignore` 排除，版本库内**不含任何图片**（`git ls-files '*.png'` = 0）。

> [1] https://www.miyoushe.com/ys/article/66426966
> [2] https://www.niji-guidelines.com/guidelines/honkai-star-rail
> [3] https://hsr.hoyoverse.com/en-us/news/125457
> [4] https://github.com/Mar-7th/StarRailRes/blob/master/LICENSE
