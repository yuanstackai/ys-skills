---
name: research-source-search
description: 从公开检索或调用方显式提供的来源记录中发现候选，保存来源与查询的对应关系，返回待核正文清单。
---

# 调研来源发现

输入为查询矩阵或显式指定的来源 JSONL，以及本次允许访问的范围。依问题选择官方资料、原始记录或社区讨论。到详情页查证之前，搜索命中只证明找到了线索。记录查询、原始出处、标题、可见摘要、已知的发布时间与限制。

从本 Skill 目录选择一条命令：

```sh
python3 scripts/search_content_sources.py --sources-file sources.jsonl --output candidates.jsonl
python3 scripts/search_content_sources.py --hn-queries queries.jsonl --max-items 5 --output candidates.jsonl
```

第一条只读取输入文件。第二条按调用方提供的查询访问 Hacker News 公开搜索接口，每条查询分别受上限约束。两者均创建新文件，保留候选身份。需要其他渠道时可由使用者提供可共享的来源记录。输入与失败恢复见[来源回执与续跑](references/来源回执与续跑.md)。
