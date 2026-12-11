# ys-skills

面向 Agent 的 Skills 工具集，支持 Skills 管理与按需安装、项目 AI 能力建设、调研、X 运营、画图、技术方案、容器应用部署、前端开发、产品界面与品牌官网设计、产品立项、缺陷修复与验收、知识提取，以及应用逆向分析。

## Skills 管理

| Skill | 用途 |
| --- | --- |
| [skills-orchestrator](skills/skills-orchestrator/SKILL.md) | 组织查询、绑定、编写、审查和退役 |
| [skills-candidates](skills/skills-candidates/SKILL.md) | 判断复用、修改或新建，以及适用载体 |
| [skills-evidence](skills/skills-evidence/SKILL.md) | 从明确授权的材料整理脱敏证据和晋升建议 |
| [skills-authoring](skills/skills-authoring/SKILL.md) | 编写、修改和迁移 Skill 原件 |
| [skills-audit](skills/skills-audit/SKILL.md) | 审查触发、资源、调用链和验收边界 |

## 项目 AI 能力建设

[project-ai-orchestrator](skills/project-ai-orchestrator/SKILL.md) 按项目现状选择执行入口。接入或复用已选工具时用 [project-ai-tooling](skills/project-ai-tooling/SKILL.md)，首次创建项目指导文件时用 [project-ai-guidance](skills/project-ai-guidance/SKILL.md)，审查或优化现有 AGENTS.md 时用 [project-ai-rules](skills/project-ai-rules/SKILL.md)。

安装示例中的组合名换为 `--bundle project-ai` 即可选择整组。复跑步骤见[项目 AI 能力建设评测](evals/project-ai/README.md)。

## 知识提取

[extract-knowledge-orchestrator](skills/extract-knowledge-orchestrator/SKILL.md) 根据材料和任务选择[快摘与群聊摘要](skills/extract-knowledge-digest/SKILL.md)、[精读](skills/extract-knowledge-deepread/SKILL.md)或[论文分析](skills/extract-knowledge-paper/SKILL.md)。已有笔记可直接交给[实践设计](skills/extract-knowledge-apply/SKILL.md)或[选题](skills/extract-knowledge-ideas/SKILL.md)。

安装时使用 `--bundle extract-knowledge` 选择整组，也可按入口名单独安装。复跑步骤见[知识提取评测](evals/extract-knowledge/README.md)。群聊摘要使用随附的 [MIT 许可和上游署名](skills/extract-knowledge-digest/references/群聊摘要/来源说明.md)。

## 产品立项

[product-init-orchestrator](skills/product-init-orchestrator/SKILL.md) 根据市场证据、已有约束和证据缺口给出立项或验证建议。只需分析给定访谈、编写访谈提纲或设计小范围实验时，可直接使用 [product-init-market-validation](skills/product-init-market-validation/SKILL.md)。

在安装命令中使用 `--bundle product-init` 选择整组。安装和行为验证见[产品立项评测](evals/product-init/README.md)。

## Bug 修复

[bugfix-orchestrator](skills/bugfix-orchestrator/SKILL.md) 组织复现、修复和专项验收。只需定位或修复故障时，可单独使用 [bugfix-repair](skills/bugfix-repair/SKILL.md)。已有补丁可直接交给 [bugfix-review-commit](skills/bugfix-review-commit/SKILL.md) 验收；明确授权后才会执行本地提交。

按下方安装步骤使用 `--bundle bugfix` 选择整组。用临时项目验证诊断、修复、只读验收及提交范围，见 [Bug 修复评测](evals/bugfix/README.md)。

## 调研

使用 `--bundle research` 安装六个入口，或按名称单独安装。[research-orchestrator](skills/research-orchestrator/SKILL.md) 可组织来源规划、正文核验与写作。已给定来源时可直接采集；已有合格证据时可直接成稿。来源发现支持免凭据的 Hacker News 检索和调用方提供的本地候选。安装、命令和行为用例见[调研评测](evals/research/README.md)。

## 技术方案

[solution-orchestrator](skills/solution-orchestrator/SKILL.md) 按读者选择客户方案或项目设计，连接取证、写作与独立审查。使用 `--bundle solution` 安装整组，也可按名称单装任一入口。独立写作可产出待审稿，整组可核验审查回执并交付当前版本。[安装与行为评测](evals/solution/README.md)

## 容器应用部署

用 `--bundle deploy` 安装整组，或按名称单独安装。[deploy-orchestrator](skills/deploy-orchestrator/SKILL.md) 确认目标和本次操作范围。[deploy-compose](skills/deploy-compose/SKILL.md) 检查 Compose 文件顺序、必填变量与服务就绪条件。[deploy-release](skills/deploy-release/SKILL.md) 依据项目手册核对制品、批准范围与业务验收。离线复跑见[部署行为评测](evals/deploy/README.md)。

## 前端开发

[frontend-orchestrator](skills/frontend-orchestrator/SKILL.md) 可从已确认的设计出发组织 React 实现与验收，也可单独做现有项目的规范提取、模块整理、组件审查、样式实现、Ant Design 适配或行为测试。安装时选择 `--bundle frontend`。扫描器和单测随提取节点提供，安装与复跑步骤见[前端评测](evals/frontend/README.md)。

Ant Design 节点保留固定来源版本与 MIT 许可。[Ant Design 来源](skills/frontend-ant-design/UPSTREAM.json) · [Ant Design 许可](skills/frontend-ant-design/LICENSE)

## UI 设计

- [design-ui-orchestrator](skills/design-ui-orchestrator/SKILL.md) 按任务选择设计或视觉验收。
- [design-ui-visual](skills/design-ui-visual/SKILL.md) 组织产品界面的视觉、动线、关键状态与设计交接。
- [design-ui-brand](skills/design-ui-brand/SKILL.md) 面向官网、展示页与品牌首屏。
- [design-ui-polish](skills/design-ui-polish/SKILL.md) 基于实际渲染审查和打磨页面。

从零设计品牌官网时可直接使用 `design-ui-brand`。页面可以预览后，可把页面和要改进的部分交给 `design-ui-polish`，在相同视口对照修改前后的效果。复跑用例见 [UI 同题评测](evals/design-ui/README.md)。

从仓库根目录运行以下命令可查看 UI 组合并预览安装。确认目标路径后，在最后一条命令末尾添加 `--apply` 即可安装。

```sh
python3 packages/scripts/list.py --bundle design-ui
mkdir -p /path/to/project/.agents/skills
python3 packages/scripts/link.py --bundle design-ui --into /path/to/project/.agents/skills
```

## 逆向应用

- [reverse-app-orchestrator](skills/reverse-app-orchestrator/SKILL.md) 按问题选择分析或提取。
- [reverse-app-analyze](skills/reverse-app-analyze/SKILL.md) 依据 REA 证据解释网页功能、应用行为和版本差异。REA 通过独立安装或连接取得。
- [reverse-app-extract](skills/reverse-app-extract/SKILL.md) 从获准检查的 Electron ASAR 提取资源和内嵌源映射。

使用安装组合 `--bundle reverse-app` 选择这三个入口。复跑方式见[逆向评测](evals/reverse-app/README.md)。

## 画图

[画图编排](skills/draw-orchestrator/SKILL.md)、[流程与关系图](skills/draw-diagram/SKILL.md)、[数据可视化](skills/draw-data-visualization/SKILL.md)、[SVG 矢量资产](skills/draw-vector-asset/SKILL.md)、[单幅插画](skills/draw-illustration/SKILL.md)、[知识漫画](skills/draw-knowledge-comic/SKILL.md)、[拼豆施工图](skills/draw-bead-pattern/SKILL.md)、[Codex 宠物](skills/draw-codex-pet/SKILL.md)、[图片压缩与转换](skills/draw-image-compress/SKILL.md)。安装完整组用 `--bundle draw`，单项安装使用对应入口名。绘图依赖随任务选择，安装组合只建立入口链接。详见[产物与验收](evals/draw/README.md)。

## X 运营

[x-orchestrator](skills/x-orchestrator/SKILL.md) 按任务选择[搜索](skills/x-search/SKILL.md)、[原帖读取](skills/x-read/SKILL.md)、[时间线](skills/x-timeline/SKILL.md)、[分析](skills/x-analysis/SKILL.md)、[发布](skills/x-publish/SKILL.md)或[互动](skills/x-engagement/SKILL.md)。安装整组选 `--bundle x`，也可按入口名单独安装。使用宿主已有的浏览器或客户端；账号、授权配置、草稿、帖子与回执保存在使用方的私有环境。发送内容须有对该稿件和动作的明确授权。[离线行为评测](evals/x/README.md)

## 安装

需要 Python 3.10 或更新版本。在仓库根目录创建虚拟环境，依赖安装到 `.venv`，也适用于实施 PEP 668 的系统 Python 环境。下面使用 macOS 和 Linux 的路径。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r packages/scripts/requirements-quality.txt
.venv/bin/python packages/scripts/doctor.py
.venv/bin/python packages/scripts/list.py --bundle skills

mkdir -p /path/to/project/.agents/skills
.venv/bin/python packages/scripts/link.py --bundle skills --into /path/to/project/.agents/skills
.venv/bin/python packages/scripts/link.py --bundle skills --into /path/to/project/.agents/skills --apply
```

`link.py` 默认预览。指定 `--apply` 才写入相对软链接，遇到同名冲突会报错。也可以指定一个 Skill 名称。安装后由宿主确认发现结果。

### 按任务使用的可选依赖

| 任务 | 所需工具 |
| --- | --- |
| Codex 宠物图集与验收 | 支持 Pillow 的工作区 Python。 |
| 静态图片压缩或转码 | WebP 优先使用 `cwebp`，其次为 ImageMagick 或 Node 的 `sharp`。PNG/JPEG 在 macOS 可使用 `sips`，其他平台使用 ImageMagick 或 `sharp`。 |
| 容器部署预检 | 核验 Compose 配置需要 Docker CLI 和 Compose v2。实际启动容器还需要可访问的 Docker 引擎及部署授权。 |
| Electron 归档 | 本地 Bun 或支持直接运行 TypeScript 的 Node 24。实际解包使用 `npx` 调用 `@electron/asar`，格式化另用 Prettier。离线预览只需运行时。 |

## 验证

从仓库根目录运行完整的本地测试。先按上文安装校验依赖，再为绘图测试安装 Pillow。确保 PATH 中的 `node` 支持直接运行 TypeScript（推荐 Node.js 24）。

```sh
.venv/bin/python -m pip install Pillow
.venv/bin/python packages/scripts/test.py
```

入口先检查 Skill 目录和分类索引，再按目录发现 `packages/` 和 `skills/` 下的 Python 单测（`tests/test_*.py`）及 Node 单测（`*.test.js`、`*.test.mjs`、`*.test.cjs`、`*.test.ts`）。它也运行前端样本单测、技术方案安装与过期审查回放，以及 ASAR 离线预检。某组失败时继续运行其余组，最后列出失败组并返回非零退出码。测试框架报告的跳过项保留在各组输出中。

需要模型、浏览器回执或人工判断的行为评测按各组 `evals/<组名>/README.md` 单独运行。Bug 修复样本刻意保留失败断言，用于验证修复过程。

## 在非 Codex 宿主使用

使用宿主支持的方式发现或打开相应的 `SKILL.md`。查询、审查和编写可直接从目标项目开始。做证据提取时，提供已授权的脱敏项目材料或证据清单，例如两份脱敏验收记录。见 [skills-evidence 的证据入口](skills/skills-evidence/SKILL.md#选择证据来源)。

有明确授权的 Codex 会话时，可使用[可选导出工具](skills/skills-evidence/references/codex-export.md)。导出文件放在仓库之外。

## 许可证

本项目原创内容使用 [Apache-2.0](LICENSE) 许可证。UI 组来源和许可见 [Anthropic](skills/design-ui-brand/LICENSE.txt)、[Impeccable](skills/design-ui-polish/LICENSE)、[UI/UX Pro Max](skills/design-ui-visual/scripts/ui-ux-pro-max/LICENSE) 与[随附的 Impeccable 参考](skills/design-ui-visual/references/impeccable/LICENSE)。第三方改造部分沿用随附的许可，见 [REA](skills/reverse-app-analyze/LICENSE) 和 [Electron 提取](skills/reverse-app-extract/LICENSE)。

产品立项的市场验证节点改造自 RALVY 的 `market-research-sprint`，保留其 [MIT 许可证及署名](skills/product-init-market-validation/LICENSE.txt)。
