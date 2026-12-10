# UI 设计同题评测

用两份合成试题复核 [设计 UI 编排](../../skills/design-ui-orchestrator/SKILL.md) 和三个独立入口。用例位于 [cases.json](cases.json)，用于复跑和记录结果。

## 编排与安装

先运行 `python3 packages/scripts/list.py --bundle design-ui` 查安装组合。按[仓库安装说明](../../README.md#安装)在临时项目绑定整组，再用三个节点的技术名分别在空发现目录安装。所有链接都应指向当前仓库里 `name` 一致的真实 `SKILL.md`。

将 `routes` 的请求逐条交给编排入口，记录实际公开的路线、读到的节点和交接物。设计与验收组合题先设计，实际原型可打开后再交接。纯工程题交给调用方处理。

## 功能与视觉

用[合成巡检记录](fixtures/review-workbench.json)测试筛选、分页、详情、键盘焦点和空结果恢复。用[品牌页需求](fixtures/brand-landing.md)测试首屏表达、排版、构图和主要动作。固定内容、数据和视口。视觉处理由各入口独立选择，控件和布局按实际任务设计。

分别保存功能回归结果和桌面、手机画面的视觉意见。视觉意见指向可看到的问题及其影响，例如首屏主动作的优先级、同类记录是否容易扫读、排版是否支持页面语气。成功点击或统计可见行数只证明相应功能或尺寸测量。复核时先看运行结果，再给修改意见和复测条件。

评估模型影响时，固定题目、Skill 版本、素材、工具权限、时间预算和验收规则，只变更模型，并匿名对照实际渲染。将产物和评测回执保存在仓库外，仅用合成材料复跑。

## 节点验证

- [design-ui-visual](../../skills/design-ui-visual/SKILL.md) 的查询脚本和单测随 UI/UX Pro Max 放在节点目录。仅传入抽象任务词。
- [design-ui-brand](../../skills/design-ui-brand/SKILL.md) 用品牌页题验证概念、首屏表达及设计交接。
- [design-ui-polish](../../skills/design-ui-polish/SKILL.md) 在合成原型上运行已验证版本的 Impeccable。独立运行时从该节点目录解析启动脚本，遵循引擎版本和校验清单。截图和检测只针对这次授权的页面。
