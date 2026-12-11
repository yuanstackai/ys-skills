# ys-skills

一套按任务安装的 Agent Skills。你可以让 Agent 完成一项具体工作，比如审查一个补丁，也可以从一组技能的总入口开始，让它组织复现、修复和验收。

[按任务选技能](#按任务选技能) · [安装到项目](#安装) · [运行测试](#验证) · [完整技能索引](docs/技能分类索引.md)

## 按任务选技能

表中的**任务名称**链接到该组总入口。只需要其中一步时，可以直接选用单项 Skill。`组合名` 是安装命令中 `--bundle` 的参数。

### 项目与交付

| 我想做什么 | 可以从哪一步开始 | 组合名 |
| --- | --- | --- |
| <a name="项目-ai-能力建设"></a>[给项目接入 AI 开发能力](skills/project-ai-orchestrator/SKILL.md) | [接入工具](skills/project-ai-tooling/SKILL.md)、[首次编写 AGENTS.md](skills/project-ai-guidance/SKILL.md)，或[整理已有规则](skills/project-ai-rules/SKILL.md) | `project-ai` |
| <a name="产品立项"></a>[判断产品是否值得立项](skills/product-init-orchestrator/SKILL.md) | 用市场证据判断是否立项。尚缺证据时，可从[访谈提纲或小范围实验](skills/product-init-market-validation/SKILL.md)开始 | `product-init` |
| <a name="技术方案"></a>[写客户方案或项目设计](skills/solution-orchestrator/SKILL.md) | 单独写作可产出待审稿。需要交付时，由整组核对审查回执与稿件版本 | `solution` |
| <a name="ui-设计"></a>[设计产品界面或品牌官网](skills/design-ui-orchestrator/SKILL.md) | 从零开始可选[产品界面](skills/design-ui-visual/SKILL.md)或[品牌官网](skills/design-ui-brand/SKILL.md)。已有可预览页面可直接做[视觉验收](skills/design-ui-polish/SKILL.md) | `design-ui` |
| <a name="前端开发"></a>[实现或维护 React 前端](skills/frontend-orchestrator/SKILL.md) | 从已确认的设计开始实现，或单独提取项目规范、整理组件与样式、适配 Ant Design、测试交互 | `frontend` |
| <a name="bug-修复"></a>[修复并验收 Bug](skills/bugfix-orchestrator/SKILL.md) | 有故障现象就从[定位与修复](skills/bugfix-repair/SKILL.md)开始。已有补丁可直接[验收](skills/bugfix-review-commit/SKILL.md)，本地提交需单独授权 | `bugfix` |
| <a name="容器应用部署"></a>[部署容器应用](skills/deploy-orchestrator/SKILL.md) | 启动前做 [Compose 预检](skills/deploy-compose/SKILL.md)。准备发布时，按项目手册[核对制品、授权和验收项](skills/deploy-release/SKILL.md) | `deploy` |

### 调研、内容与运营

| 我想做什么 | 可以从哪一步开始 | 组合名 |
| --- | --- | --- |
| <a name="调研"></a>[做调研并写报告](skills/research-orchestrator/SKILL.md) | 可从 Hacker News 或本地候选中找来源。已有来源可直接采集，已有核验证据可直接成稿 | `research` |
| <a name="知识提取"></a>[从材料中提取知识](skills/extract-knowledge-orchestrator/SKILL.md) | 按材料选[快摘与群聊摘要](skills/extract-knowledge-digest/SKILL.md)、[精读](skills/extract-knowledge-deepread/SKILL.md)或[论文分析](skills/extract-knowledge-paper/SKILL.md)。已有笔记可用于[实践设计](skills/extract-knowledge-apply/SKILL.md)或[选题](skills/extract-knowledge-ideas/SKILL.md) | `extract-knowledge` |
| <a name="画图"></a>[画图或处理图片](skills/draw-orchestrator/SKILL.md) | 画[关系图](skills/draw-diagram/SKILL.md)、[数据图](skills/draw-data-visualization/SKILL.md)、[矢量图](skills/draw-vector-asset/SKILL.md)、[插画](skills/draw-illustration/SKILL.md)、[漫画](skills/draw-knowledge-comic/SKILL.md)、[拼豆图](skills/draw-bead-pattern/SKILL.md)或 [Codex 宠物](skills/draw-codex-pet/SKILL.md)。已有图片可直接[压缩或转码](skills/draw-image-compress/SKILL.md) | `draw` |
| <a name="x-运营"></a>[运营 X 账号](skills/x-orchestrator/SKILL.md) | 从[搜索](skills/x-search/SKILL.md)、[原帖](skills/x-read/SKILL.md)或[时间线](skills/x-timeline/SKILL.md)进入[分析](skills/x-analysis/SKILL.md)。[发布](skills/x-publish/SKILL.md)与[互动](skills/x-engagement/SKILL.md)需对具体稿件和动作取得授权 | `x` |

### 工具维护与应用分析

| 我想做什么 | 可以从哪一步开始 | 组合名 |
| --- | --- | --- |
| <a name="skills-管理"></a>[管理和维护 Skills](skills/skills-orchestrator/SKILL.md) | 查询、绑定或退役可从总入口开始。单项工作可选[整理授权证据](skills/skills-evidence/SKILL.md)、[判断是否值得新建](skills/skills-candidates/SKILL.md)、[编写与迁移](skills/skills-authoring/SKILL.md)或[审查现有 Skill](skills/skills-audit/SKILL.md) | `skills` |
| <a name="逆向应用"></a>[分析已发布应用](skills/reverse-app-orchestrator/SKILL.md) | 用 [REA 分析功能与版本差异](skills/reverse-app-analyze/SKILL.md)，或从获准检查的 [Electron ASAR 提取资源和源映射](skills/reverse-app-extract/SKILL.md) | `reverse-app` |

## 安装

```mermaid
flowchart TD
    A{"这次需要什么？"} -->|"多个步骤"| B["选组合名"]
    A -->|"一项具体工作"| C["选单个 Skill 名"]
    B --> D["预览将要创建的链接"]
    C --> D
    D --> E["确认目标目录后，加 --apply 安装"]
    E --> F["回到目标项目，确认 Agent 能找到入口"]
```

以下命令适用于 macOS 和 Linux。进入本仓库根目录，准备 **Python 3.10 或更新版本**。

**1. 准备环境。** 使用项目虚拟环境安装依赖，也适用于启用了 PEP 668 的系统 Python。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r packages/scripts/requirements-quality.txt
.venv/bin/python packages/scripts/doctor.py
```

**2. 选择并预览。** 以下示例给目标项目安装 Skills 管理组合。把 `/path/to/project` 换成你的项目路径。

```sh
dest="/path/to/project/.agents/skills"
mkdir -p "$dest"
.venv/bin/python packages/scripts/list.py --bundle skills
.venv/bin/python packages/scripts/link.py --bundle skills --into "$dest"
```

**3. 确认后安装。** 在同一终端运行下方命令，然后在目标项目的 Agent 中确认能找到 `skills-orchestrator`。

```sh
.venv/bin/python packages/scripts/link.py --bundle skills --into "$dest" --apply
```

脚本创建指向本仓库的相对软链接。遇到同名冲突会停止。安装其他组合时替换 `--bundle skills` 中的组合名。只装一个入口时，把整个 `--bundle skills` 换成 Skill 名，例如 `skills-audit`。

### 在非 Codex 宿主使用

按宿主支持的方式发现或打开对应的 `SKILL.md`。提取证据时，可直接提供[已授权的脱敏材料](skills/skills-evidence/SKILL.md#选择证据来源)。如需读取 Codex 会话，在明确授权范围后使用[可选导出工具](skills/skills-evidence/references/codex-export.md)，导出文件放在仓库外。

### 按任务使用的可选依赖

| 任务 | 什么时候需要额外工具 |
| --- | --- |
| Codex 宠物 | 生成和验收图集需要在工作区 Python 安装 Pillow。 |
| 图片压缩或转码 | WebP 优先使用 `cwebp`，其次为 ImageMagick 或 Node 的 `sharp`。PNG/JPEG 在 macOS 可用 `sips`，其他平台可用 ImageMagick 或 `sharp`。 |
| 容器部署 | 配置预检需要 Docker CLI 和 Compose v2。实际启动还需要可访问的 Docker 引擎和部署授权。 |
| 应用分析与提取 | 分析需要独立安装或连接 REA。ASAR 离线预览需要 Bun 或可直接运行 TypeScript 的 Node.js 24。实际解包通过 `npx` 调用 `@electron/asar`，格式化另用 Prettier。 |
| X 运营 | 使用宿主已有的浏览器或客户端。账号、授权配置、草稿、帖子与回执保存在使用方的私有环境。 |

## 验证

**运行仓库测试。** 完成上面的环境准备，在 PATH 中提供支持直接运行 TypeScript 的 Node.js（推荐 24），然后在仓库根目录运行以下命令。

```sh
.venv/bin/python -m pip install Pillow
.venv/bin/python packages/scripts/test.py
```

| 统一入口运行的检查 | 覆盖内容 |
| --- | --- |
| 仓库结构 | Skill 目录、分类索引与登记的一致性 |
| 模块单测 | 自动发现 `packages/` 和 `skills/` 中的 Python 单测（`tests/test_*.py`）和 Node 单测（`*.test.js`、`*.test.mjs`、`*.test.cjs`、`*.test.ts`） |
| 离线样例 | 前端样本单测、技术方案安装、过期审查回执拦截、ASAR 提取预检 |

某组失败后，其余组会继续运行。最后列出失败组并返回非零退出码。跳过项显示在各组输出中。

**验证 Agent 的实际行为。** 需要模型、浏览器回执或人工判断时，按任务打开对应的复跑说明。Bug 修复评测里的样本故意保留失败断言，供 Agent 练习诊断和修复。

| 任务方向 | 评测说明 |
| --- | --- |
| 项目与交付 | [项目 AI](evals/project-ai/README.md) · [产品立项](evals/product-init/README.md) · [技术方案](evals/solution/README.md) · [UI 设计](evals/design-ui/README.md) · [前端](evals/frontend/README.md) · [Bug 修复](evals/bugfix/README.md) · [部署](evals/deploy/README.md) |
| 调研与工具 | [调研](evals/research/README.md) · [知识提取](evals/extract-knowledge/README.md) · [画图](evals/draw/README.md) · [X 运营](evals/x/README.md) · [逆向分析](evals/reverse-app/README.md) |

## 许可证

原创内容采用 [Apache-2.0](LICENSE)。第三方资源的许可与署名随对应模块提供。

| 模块 | 来源与许可 |
| --- | --- |
| UI 设计 | [Anthropic](skills/design-ui-brand/LICENSE.txt) · [Impeccable](skills/design-ui-polish/LICENSE) · [UI/UX Pro Max](skills/design-ui-visual/scripts/ui-ux-pro-max/LICENSE) · [随附的 Impeccable 参考](skills/design-ui-visual/references/impeccable/LICENSE) |
| 前端开发 | [Ant Design 固定来源版本](skills/frontend-ant-design/UPSTREAM.json) · [MIT 许可](skills/frontend-ant-design/LICENSE) |
| 知识提取与产品立项 | [群聊摘要的 MIT 许可和上游署名](skills/extract-knowledge-digest/references/群聊摘要/来源说明.md) · [RALVY 市场验证工具的 MIT 许可及署名](skills/product-init-market-validation/LICENSE.txt) |
| 应用分析与提取 | [REA](skills/reverse-app-analyze/LICENSE) · [Electron 提取](skills/reverse-app-extract/LICENSE) |
