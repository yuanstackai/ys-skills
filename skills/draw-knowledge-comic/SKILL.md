---
name: draw-knowledge-comic
description: 当用户要将教学材料、概念、人物传记或历史事件制作成多格知识漫画，或仅需要分镜、漫画提示词及指定页重绘时使用。交付漫画页面及图片式PDF，不用于演示文稿、文章配图或平台发布。
metadata:
  version: 1.117.4
  upstream: https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-comic
---

# 知识漫画制作

一个独立业务任务：把已认可教学材料转成有明确阅读顺序和人物连续性的漫画。分镜、人物表、页面提示词、绘图、合并是本任务内部操作，不登记成SOP节点；本入口不调度PPT或IP内容SOP。来源与MIT见[来源与维护](references/来源与维护.md)。

## 输入、输出与边界

输入是用户已授权的教学材料、目标读者/语言、页数或页范围、可选人物与艺术参照；事实或历史细节未知则注明并暂停相应表述，不编造证据。故事改编与虚构对白要与来源事实区别。

产物留项目 `comic/<topic-slug>/`：analysis.md、storyboard.md、可选characters/、独立prompts/NN-{cover|page}-<slug>.md、编号位图、可选图片式PDF。它不是可编辑PPT或发布包。已存在合格分镜/提示词可直接用于局部请求，不重跑无关上游；已有选择与任务授权优先，不因缺EXTEND.md阻塞单次任务。

| 请求 | 必要输入 | 输出与停止点 |
|---|---|---|
| 完整漫画 | 教学材料与当前范围 | 分镜、人物定义、提示词、页图；需要时合并PDF |
| --storyboard-only | 教学材料 | analysis/storyboard及必要人物定义，停止绘图 |
| --prompts-only | 材料或合格分镜 | 分镜与保存提示词，停止绘图 |
| --images-only | 合格保存提示词，内嵌样式/页内容 | 选定页图片与可选PDF，缺字段只补对应页 |
| --regenerate N或2,5,8 | 指定页当前提示词及修改目标 | 先更新提示词，再生成新候选，只重做受影响页 |

## 兼容任务选项与参照图

保留--art、--tone、--layout、--aspect、--lang、--ref、--batch-size及上表局部选项；它们是本Skill任务参数，PDF脚本只接受目录与--output。当前请求覆盖用户偏好，批量参数限定1–8。预设可按--style或直接命名选择，按自身preset额外规则执行，不把manga+neutral视为完整ohmsha。

用户参照与人物表分开：文件复制到项目refs/NN-ref-<slug>，会话图按工具实际支持方式使用；用途记录direct/style/palette。每页保存提示词记录references（ref_id、filename、usage），direct图存在且支持多参照时与人物表一起传；只支持一张时，反复出现人物的身份参照优先，用户样式/配色转为文字说明。style/palette提取明确线条、纹理、氛围或hex颜色写进每页提示词。无文件路径但工具可使用会话图时不强求上传；无法取得引用图时只报告这一参照缺口或用用户认可的文字特征，不假称直接引用成功。

## 分镜与视觉方法

按需读取自身[分析](references/analysis-framework.md)、[分镜模板](references/storyboard-template.md)、[人物模板](references/character-template.md)、[详细执行方法](references/workflow.md)和[局部流程](references/partial-workflows.md)，不加载其他业务Skill的正文或状态。

视觉维度独立选择：6种art（ligne-claire/manga/realistic/ink-brush/chalk/minimalist），7种tone（neutral/warm/dramatic/romantic/energetic/vintage/action），7种layout（standard/cinematic/dense/splash/mixed/webtoon/four-panel）。资源分别在references/art-styles、tones、layouts；选择前可读[自动匹配](references/auto-selection.md)。

5种预设保留其额外方法：ohmsha的视觉隐喻和道具揭示、wuxia的水墨动作、shoujo的情绪与装饰、concept-story的符号与成长弧、four-panel的起承转合及简化人物；选定后读取自身references/presets/<name>.md。ohmsha的详细方法另见[说明](references/ohmsha-guide.md)。用户人物选择优先；四格/单页等简单角色可用文字描述，不强制生成角色表。反复出现的复杂角色先生成角色表，再作每页直接参照；不支持参照的后端使用明确内嵌人物描述并说明一致性限制。

分镜明确格序、动作、视角、对白与知识点；科学概念可以用隐喻，但不能使因果关系或历史事实变形。按当前分镜记录的aspect生成（默认3:4，用户可选4:3/16:9），基础模板的示例比例不覆盖当前选择。

## Image Generation Tools

默认使用宿主的图像生成工具。若用户指定其他后端，核对其输入、输出和授权范围。无法生成时交付分镜和提示词，注明缺少的后端。

每个最终提示词先按[基础模板](references/base-prompt.md)保存为文件，包含当前art/tone/layout、比例、语言、人物、格内容与参照角色，随后才绘图。后端不支持aspect参数时写入提示词；参照图使用真实路径或工具支持的会话图，输出位置以返回资产为准。字符表先完成，再按后端实际批量能力处理已保存的独立页；批量默认4、限制1–8，只重试失败项一次。会话ID仅在工具支持时使用，不冒充跨调用人物一致性的保证。

错误对白或乱码通过修正提示词重绘；不用代码覆盖生成图内文字。已有候选保留以供比较；后处理仅允许不改变正文/核心构图的裁剪、缩放、压缩和格式转换。

## 本地导出与偏好

PDF代码唯一位于scripts/merge-to-pdf.ts。使用已可用Bun或Node.js24+及真实pdf-lib：`<runtime> <skill-dir>/scripts/merge-to-pdf.ts <comic-dir> --output <new.pdf>`。脚本按编号排序，排除时间戳备份、拒绝重复编号和已有输出；PDF排他写入，不隐式下载运行时或依赖。

偏好只按授权读取，原`.baoyu-skills/baoyu-comic/EXTEND.md`项目/XDG/用户路径作为兼容输入保留，不是旧Skill调用入口；写入持久偏好仅在用户要求时。Schema、初次设置和水印方法分别见references/config/preferences-schema.md、first-time-setup.md、watermark-guide.md。材料、提示词、私有参照与凭据不进入公开仓库或共享报告。

## 验收与恢复

检查教学事实忠实、隐喻边界、格序和对白可读性、人物连续性、语言/比例/页范围、所选预设额外约束。PDF实际页数/顺序与选定页面一致；脚本成功只是技术检查。没有真实页面实看时标“待视觉验收”，不宣布漫画完成。返工只更新指定提示词与页图，合并新输出；授权不足或能力缺失保留现有有效产物与恢复条件。内容制作不包含上传、发布、依赖安装、Git提交或推送。
