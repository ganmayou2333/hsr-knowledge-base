# Honkai: Star Rail · Data Knowledge Base (HSR)

> **Languages:** [简体中文 (zh-Hans)](../README.md) · [繁體中文 (zh-Hant)](README_zh-Hant.md) · [English (en)](README_en.md) · [日本語 (ja)](README_ja.md) · [한국어 (ko)](README_ko.md)

> **Mirror status:** Some pages contain unofficial localization; check each page's source notes. Where evidence is missing, the source and synchronization status are unknown. The online Wiki currently covers Simplified Chinese only. See the [provenance inventory](mirror-provenance.md) (Chinese).

An **Obsidian**-based data knowledge base for *Honkai: Star Rail*, systematically organizing game data and materials such as characters, Light Cones, items, Relics, the Simulated Universe, quest texts, and world-building. Pages are linked via wikilinks, supporting structured search and quick navigation. In addition to Simplified Chinese, multilingual mirrors are provided in English / Traditional Chinese / Japanese / Korean.

> Data version baseline: 4.7 (4.7 content added: 2026-11-11, measured 2026-11-14; includes the new character Star God★Aha (entity ID 1511), 2 new Light Cones, 2 new Planar Ornaments, 6 version events + 1 season (入画奇航), and 3 new enemies. Previous baseline 4.6: content added 2026-09-28 — the new character Pearl, the new Light Cone "Colors for Tomorrow", and two new Relics [Dreamlit Actor and The Edacious Heretic](https://hsr.hoyoverse.com/en-us/news/166468) (names confirmed in the official 4.6 update notice; mirror completeness is tracked separately); documentation aligned 2026-09-30)

---

## Content Structure

| Directory | Content | Size (detail files) |
|---|---|---|
| `character/` | Character library (archived by 9 Paths, 4-level index) | 94 |
| `lightcone/` | Light Cone library (archived by Path, 4-level index) | 172 |
| `items/` | Item library (categorized by use, 4-level index) | 3829 |
| `relic/` | Relic library (Cavern Relics / Planar Ornaments) | 64 |
| `simulated/` | Simulated Universe library (Blessings / Curios / Events / Occurrences / Divergent Universe) | 1793 |
| `quest/` | Quest text library (Trailblaze / Companion / Adventure missions) | 0 [1] |
| `worldview/` | World-building library (Aeons / Factions / Locations / Glossary / Relationships) | 0 [1] |
| `货币战争/` | Currency War library (standalone auto-chess mode: gameplay / characters / bonds / equipment / seasons) | 0 [1] |
| `rules/` | Rules library (combat mechanics / status priority / exceptions) | 0 [1] |
| `events/` | Events library (version / permanent / rerun events, added v1.13) | 12 |
| `enemies/` | Enemies library (normal / elite / boss / weekly, added v1.13) | 180 |
| `stages/` | Stages library (Cavern of Corrosion / Echo of War / Stagnant Shadow / material stages, added v1.13) | 2 |
| `音乐/` | Music library (album details + tracks, added v1.15) | 20 |
| `data/en_us/` `data/zh_tw/` `data/ja_jp/` `data/ko_kr/` | Multilingual mirrors (**committed** English 5,722 / Traditional Chinese 5,715 / Japanese 5,717 / Korean 5,700; working tree 5,722 / 5,715 / 5,717 / 5,700, clean-worktree snapshot) | ~5,710 each |

> The index hierarchy is unified as: Main Index → Category / Path Index → Rating Index (rarity) → Details. Size counts **detail files only** (= files carrying `> 实体ID：` metadata, excluding index and group files; measured 2026-11-14).
> [1] `quest/` `worldview/` `货币战争/` `rules/` are **document-type entries** (indexes / specs / world-building prose) without `> 实体ID：` metadata, so they count as **0** under this convention; their raw file counts are 5 / 17 / 7 / 5 (indexes included).

---

## Online Wiki

- Site: https://ganmayou2333.github.io/hsr-knowledge-base/ (auto-deployed via GitHub Pages on push to main)
- Local preview: run `python wiki/build_wiki.py` then open `wiki/index.html`
- Note: icons are fetched from StarRailRes during CI build and are **not committed to version control**, but they **are published together with the site artifacts** (the GitHub Pages site and the PR check packages both contain them); the published site must carry the AGPL-3.0 license text and the StarRailRes copyright notice.

## License

- This project is **free and non-commercial**. What may be redistributed under this repository's license is **only the code, the scripts and the data-compilation results**; game text, assets and the data itself are **outside the scope of this repository's grant**.
- **License layers** — this repository carries three sources and three licenses at once, and they **must not be conflated**:

| Content | License | Notes |
|---|---|---|
| Code, scripts and the Wiki generator written for this repository | AGPL-3.0 (see [LICENSE](../LICENSE)) | The maintainer's choice, not an upstream requirement; not a single line of this repository's scripts is taken from StarRailRes |
| Compilation, annotations and explanatory writing authored in this repository | AGPL-3.0 | Contains no original game text or third-party expression |
| Data compilation taken from [StarRailRes](https://github.com/Mar-7th/StarRailRes) (Simulated Universe Blessings / Curios / Events / Occurrences, item classification, character skills, Light Cone superimposition) | AGPL-3.0 (upstream constraint) | This part **may not be relicensed under a more permissive license** such as MIT / Apache / CC |
| Expression taken from Bilibili BWIKI | CC BY-NC-SA 4.0 | The BY / NC / SA obligations apply; **not** merged into this repository's AGPL grant |
| Official miHoYo Community Wiki (miyoushe) | Official content; its entries state "no reproduction" | Only **factual fields** are extracted; no full prose is reproduced |
| Game text, assets and the data itself | © HoYoverse (miHoYo) | **Outside this repository's license grant** |
| `wiki/` site icons | AGPL-3.0 ([Mar-7th/StarRailRes](https://github.com/Mar-7th/StarRailRes)) | Fetched at build time, **not committed to version control**; **published with the site artifacts**; copyright stays with the original project and its rights holders |

- **License text**: `LICENSE` is the standard GNU Affero General Public License **Version 3 (19 November 2007)** text; the project has **not** opted for "or any later version", so the license is `AGPL-3.0-only`. The standard text must not be altered; narrowing statements belong in the README / NOTICE.
- **Scope of AGPL-3.0 (important)**: the license **covers only** the repository's **code, scripts and data-compilation results**; **game text, assets and the data itself are not covered** and require separate compliance with HoYoverse's official fan-creation guidelines — **no one may redistribute game assets on the strength of this repository's AGPL grant**.
- **Relation to upstream (AGPL Section 5, final paragraph, "aggregate")**: merely placing this work side by side with independent works on the same medium does **not** extend AGPL to those independent parts; but expressive content taken from StarRailRes (Blessing / Curio / Event texts, etc.) and adaptations of it must, when redistributed, be licensed as a whole under AGPL-3.0 and **may not be relicensed under a more permissive license**. The code and compilation written here could have been licensed differently; they are published under AGPL-3.0 for the simplicity of a single license and the lower compliance cost.
- **Why the repository is not relicensed as CC BY-NC-SA 4.0**: the NC (non-commercial) and SA terms are additional restrictions that AGPL does not permit, so the two strong copyleft licenses cannot both be satisfied; besides, much of the content derives from StarRailRes data and official HoYoverse text and was never this repository's to relicense.
- Game assets and text are © **HoYoverse**, used per official fan-creation guidelines. Icons are **not committed to version control**, yet they **are published with the Pages site and the PR check artifacts** (`icon/**`); the site must carry the full AGPL-3.0 text and the StarRailRes copyright notice.
- Third-party sources and license details: see [NOTICE.md](../NOTICE.md).

---

## Data Sources

See [Data Sources](data-sources.md) for details:

- **hsr.nanoka.cc**: Base data and details for characters / Light Cones / items / Relics
- **miHoYo Community Wiki** (bbs.mihoyo.com/sr/wiki): Character encyclopedia, Relic origins & acquisition, Simulated Universe Paths / rarity / event texts
- **Official website**: Official materials
- **StarRailRes open-source repository** (github.com/Mar-7th/StarRailRes): the **primary data source** for Simulated Universe data (Blessings / Curios / Events / Occurrences JSON), already committed with a source note on every file, and also used for item classification, character skills, Light Cone superimposition and icon references; the "verification-only" mode is **planned, not yet implemented**

---

## Usage

1. Open this directory as a vault in **Obsidian**.
2. Enter from each library's main index, then browse along "Category / Path → Rating → Details".
3. Material / Relic / Light Cone references inside character files are wikilinks and can be clicked directly.
4. Search can directly look up character / item / Light Cone names.

---

## Standards & Documents

| Document | Description |
|---|---|
| [格式规范与要求.md](../格式规范与要求.md) | Format standards master (directory / naming / fields / wikilinks / version v1.17, Simplified Chinese) |
| [协作要求与行动准则.md](../协作要求与行动准则.md) | Project collaboration requirements & code of conduct |
| [数据来源.md](../数据来源.md) | Data sources, coverage & copyright notes |
| [遗器规则.md](../遗器规则.md) | Relic rules |
| [SRR图包来源.md](../SRR图包来源.md) | SRR full image pack source notes |
| [update.md](../update.md) | Update changelog |
| [待办清单.md](../待办清单.md) | Data completion & extension backlog |
| [multilang_index.md](multilang_index.md) | Multilingual data index (4-language file statistics) |
| [multilang_final_report.md](multilang_final_report.md) | Multilingual final coverage report |

---

## Copyright Notice

> **© miHoYo. All rights reserved.** All Honkai: Star Rail assets belong to miHoYo; other rights belong to their respective owners. This is an unofficial, non-commercial fan compilation, not affiliated with or endorsed by HoYoverse.

- The game name, characters, art resources, and text are copyrighted by **HoYoverse (miHoYo)**. This repository is for **non-commercial personal use** only, following the official fan/derivative creation guidelines of each region.
- **Applicable regions & guideline versions**:

| Region | Official guideline | Version & release date |
|---|---|---|
| Mainland China | Honkai: Star Rail Fan Works Creation Guide | V1.0 (2023-04-17) → V2.0 (2024-08-23) → **V3.0 (2025-07-15, current)**[1] |
| Japan | Honkai: Star Rail fan creation guidelines (miHoYo / COGNOSPHERE) | Current version (verified 2026-02-21)[2] |
| Other regions (outside Mainland China & Japan) | Honkai: Star Rail Fan Creations Guide | V1.0 (2023-04-22) → **V2.0 (2024-08-23, current; officially stated not applicable to Mainland China and Japan)**[3] |

- Simulated Universe data is mainly taken from **StarRailRes** (github.com/Mar-7th/StarRailRes, **AGPL-3.0**)[4]; that data compilation is bound by the upstream AGPL-3.0, and on that basis this repository adopts **GNU Affero General Public License v3.0 (AGPL-3.0, no "or any later version" option, i.e. `AGPL-3.0-only`)**. That is the **maintainer's choice**, not an upstream compulsion: not a single line of this repository's scripts comes from StarRailRes. See [LICENSE](../LICENSE). Referencing icons at build time creates no license obligation for this repository, but **icons published with the site must be accompanied by the license text**.
- Other data sources are listed in [Data Sources](data-sources.md).
- Third-party image packs (StarRailRes_repo/) are not included in version control.

> [1] https://www.miyoushe.com/ys/article/66426966
> [2] https://www.niji-guidelines.com/guidelines/honkai-star-rail
> [3] https://hsr.hoyoverse.com/en-us/news/125457
> [4] https://github.com/Mar-7th/StarRailRes/blob/master/LICENSE
