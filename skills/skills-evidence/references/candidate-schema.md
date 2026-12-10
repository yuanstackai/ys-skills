# AI 能力候选数据模型

## JSONL 字段

```json
{
  "candidate_id": "cap-YYYYMMDD-001",
  "proposal_version": "v1",
  "title": "能力名称",
  "observed_behavior": "从会话中观察到的重复行为",
  "frequency_signal": "重复频率或证据说明",
  "source_threads": ["thread_id"],
  "source_paths": ["rollout_path"],
  "recommended_surface": "global_agents | project_agents | skill | agent | prompt | hook | sop | script | plugin | observe",
  "scope": "global | project | workspace | unknown",
  "target_path": "建议落地路径",
  "risk": ["隐私", "误触发", "过度泛化"],
  "verification": ["回放样例", "结构校验", "人工审查"],
  "proposal_path": "promotion proposal 路径",
  "status": "proposed | approved | applied | rejected | observing",
  "user_decision": "pending | approved | rejected",
  "created_at": "ISO-8601"
}
```

## 状态含义

| 状态 | 含义 |
|---|---|
| `proposed` | 已输出建议，等待用户确认 |
| `approved` | 用户确认可落地，但尚未修改文件 |
| `applied` | 已落地并完成基础验证 |
| `rejected` | 用户拒绝，不再自动提示 |
| `observing` | 有价值但证据不足，继续观察 |

## 最小证据

每条候选至少需要：

- 一个 thread id 或文件路径。
- 路径使用匿名证据指针或目标作用域内的相对路径，不保存真实个人目录；确认绑定具体 candidate_id 和当前提案范围/版本。
- 一句可复核的观察。
- 推荐载体和作用域。
- 至少一个风险。
- 至少一个验证方式。
