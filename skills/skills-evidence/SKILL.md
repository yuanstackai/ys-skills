---
name: skills-evidence
description: 当用户要求从明确授权的 Codex 记录或项目证据提取长期 AI 能力候选及晋升建议时使用；只交付脱敏证据和 proposal，不直接改写长期资产。
---

# AI 能力证据提取

## 目标

从 Codex 使用记录和项目上下文中提取可复用 AI 能力候选，并输出可审查的晋升建议。默认只做候选判断和 proposal，不直接修改 `AGENTS.md`、skills、agents、hooks 或 SOP。

## 输入

- 必需：分析范围，默认当前项目级。
- 可选：时间范围、项目路径、关键词、线程数量、是否包含归档会话。
- 可选：指定 `thread_id`、`rollout_path` 或已导出的 session manifest。

## 工作流

1. 判断范围：
   - `全局`：只提取跨项目稳定偏好、安全边界和通用工作流。
   - `项目级`：只提取当前仓库或用户指定项目的规则、流程和能力。
   - 未指定时默认项目级，并单独标注“可能适合全局”的候选。
2. 收集证据：
   - 优先使用用户提供的脱敏 manifest 或已授权的项目材料。只有本轮请求与既有授权明确覆盖会话分析时，才通过下述脱敏脚本处理指定范围的 `state_5.sqlite` thread 索引和必要 session JSONL；Agent 不直接读取原始会话正文来绕过脱敏。
   - 使用 Python 3 直接运行原件目录下的 [extract_codex_sessions.py](scripts/extract_codex_sessions.py)。脚本只读取显式指定的会话数据源与授权范围。
   - 会话来源与脚本位置分开：只读取本次用户授权的会话范围，明确的数据根目录通过 `--codex-home` 传入；`CODEX_HOME` 仅表示会话数据来源，不用于拼接 Skill 路径。
   - 默认使用 `--redaction-level strict`，以已知格式过滤凭据和路径，结果仍遵守下述隐私复核要求。只有用户明确要求本机排障且结果不离开本机时才用 `standard`，即使仅索引也必须指定本机普通临时输出文件。
   - 显式传入已确认的 `--codex-home`；选择已授权的 `--thread-id`（可重复）、`--cwd-exact`、字面包含筛选 `--cwd-contains` 或覆盖全部项目的 `--all-threads`，后者只用于明确全范围授权。空范围和非正预算拒绝，不先导出其他项目再筛选。
   - 当前脚本筛选的是线程/工作区，不支持时间或单个消息区间；正文是有数量上限的样本，不代表全文。授权仅覆盖时间/消息区间或孤立 rollout 文件时，使用用户提供的范围内脱敏材料，或说明筛选能力缺口，不扩大为整个线程或完整历史。
   - 默认 `--content-mode index`，不读取或导出标题、首条消息和会话摘要，路径与文件名使用稳定匿名标签。确需正文样本且授权覆盖时显式选择 `messages` 并用 `--output` 写仓库外的普通临时文件；设备及符号链接目标拒绝，不把未复核片段直接输出给模型。
   - 严格模式在输出前执行二次泄漏门禁；发现未脱敏凭据、私网 IP 或用户主目录时停止生成，并且只报告泄漏类型。
   - manifest 只作为本地临时分析输入，不提交到 Git，不作为长期知识资产保存。
   - 自动匹配只覆盖已知凭据格式、家目录及已知工作区等模式，不证明已识别所有客户名、合同信息、人物或文件名。正文结果须先在本机完成业务敏感复核；无法确保匿名化时使用索引或用户提供的已脱敏摘要，不读取可疑片段来“人工补脱敏”。
   - 结合项目 `AGENTS.md`、`.codex/skills/`、`.codex/sops/`、`.codex/agents/` 和相关调研报告。
3. 提取候选：
   - 识别重复任务、反复纠正、稳定偏好、失败命令、可复用流程、发布闸门和项目边界。
   - 丢弃一次性需求、偶发偏好、不可验证结论和敏感业务原文。
4. 分流载体：
   - 使用 [surface-decision-matrix.md](references/surface-decision-matrix.md) 判断进入全局 AGENTS、项目 AGENTS、skill、agent、prompt、hook、SOP、script、plugin 或暂不沉淀。
5. 输出 proposal：
   - 按 [promotion-proposal.md](templates/promotion-proposal.md) 输出候选表和晋升建议。
   - 每条候选必须包含具体 `candidate_id`、当前 proposal 版本、脱敏证据、适用范围、推荐载体、风险、验证方式和用户确认项。候选身份用于晋升决定，不创建另一套 Skill 节点或执行状态。

## 输出格式

本能力只归属 `skills-orchestrator`，也可以由用户直接请求；其他 SOP 不调用它或读取其正文。返回候选与缺口后结束，不自行进入编写或审查。

```markdown
## AI 能力提取结论
- 范围：
- 数据来源：
- 结论：

## 候选清单
| candidate_id | proposal 版本 | 候选 | 推荐载体 | 作用域 | 证据 | 风险 | 验证方式 | 建议状态 |
|---|---|---|---|---|---|---|---|---|

## 建议立即晋升

## 建议暂存观察

## 需要用户确认
```

## 停止条件

- 用户要求直接修改全局或项目长期资产，但没有明确确认具体候选。
- session 内容包含密钥、合同敏感条款、客户隐私或不可共享材料，且无法脱敏。
- 证据不足以判断重复性、稳定性或可验收性。
- 候选混入无关目标且边界不清时，先澄清或调整职责；同一业务目标的组合按 SOP 标准判断，不按步骤或角色数机械拆分。
- 严格脱敏后仍无法安全保留必要证据；停止导出，改用人工提供的证据指针。

## 常见错误

- 不要把项目规则误写进全局 `AGENTS.md`。
- 不要把确定性解析任务写进 skill；应放脚本。
- 不要把机械拦截写成 skill；应放 hook。
- 不要把一次性 prompt 包装成长期能力。
- 不要自动修改长期资产；必须先输出 proposal 并等待用户确认。

## 参考

- [surface-decision-matrix.md](references/surface-decision-matrix.md)
- [candidate-schema.md](references/candidate-schema.md)
- [privacy-rules.md](references/privacy-rules.md)
