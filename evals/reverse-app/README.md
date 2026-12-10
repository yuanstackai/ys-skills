# 逆向评测

用同一份合成网页复核用户动作、页面就绪状态和结果，用独立的合成 ASAR 验证提取预检。脚本可从公开仓库运行。Python 脚本只用标准库，Electron 检查需要 Node.js 24 或支持直接运行 TypeScript 的兼容版本。

## 网页证据

从仓库根目录运行 `python3 evals/reverse-app/web_fixture.py`。它会监听随机的本地回环端口，打印首页 URL。用已接入的 REA `capture_browser_scenario` 分别打开该首页，执行下表的操作。表格列出报告所需的最少证据字段。

| 用例 | 搜索词 | 采样与预期 |
| --- | --- | --- |
| `matching_result` | `blue` | 提交表单，等待 `#results[data-state="ready"]`，拍取 DOM。结果列表只有 `Blue Lamp`。 |
| `empty_result` | `missing` | 提交表单并等待同一就绪标记，拍取 DOM。状态为 `ready`，列表为空。 |
| `navigation_only` | `blue` | 提交表单，只保存最终 URL。对实际展示保留未知。 |

工具动作使用 `fill`、`click`，在两个需要结果的用例中再执行 `wait_for`。为每步提供 `step_id`。通过 CSS 定位器选中 `#q`、`#search` 和结果就绪标记，为 `fill` 使用 `source: literal` 的输入值。结果用例在 `capture.at_end` 中选择 `url` 与 `dom`，导航用例只选择 `url`。

每个场景开一个独立捕获。将捕获结果整理成一个仓库外的 JSON 对象，键为表格中的三个用例名。每项包含从工具回执取得的 `evidence_id` 和最终 `url`。从 `#results` 采集到 DOM 时，`dom` 记录 `state`（就绪属性）和 `items`（列表文本数组）。仅采集 URL 的用例将 `dom` 设为 `null`。

用 `python3 evals/reverse-app/check_web_evidence.py /path/to/receipts.json` 校验。脚本检查整理后的字段与预期是否一致。原始工具回执保存在本地，用于追溯证据来源。评测过程不需要真实账户或业务数据。

## Electron 提取预检

- `python3 evals/reverse-app/check_asar_dry_run.py` 生成临时 ASAR，核对输入、输出和预检状态，确认预检未创建提取目录。
- `node --test skills/reverse-app-extract/scripts/main.test.ts` 覆盖源映射路径、符号链接边界与异常映射处理。

上述结果分别对应受控网页观测和本地提取预检，报告时记录工具、采样范围和未观察到的部分。
