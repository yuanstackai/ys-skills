# 调研行为评测

[六个用例](cases.json)及其[虚构输入](fixtures/)可在离线环境复跑。前四题覆盖查询规划、来源发现、访问受阻和近期素材，后两题沿用报告综合的样本外推与业务回读案例。线上搜索可另外验证，实际搜索结果留在试验目录。

## 安装与复跑

从仓库根目录执行。完整安装和每个单项安装分别使用空的发现目录。

```sh
trial=$(mktemp -d)
mkdir -p "$trial/.agents/skills"
python3 packages/scripts/link.py --bundle research --into "$trial/.agents/skills"
python3 packages/scripts/link.py --bundle research --into "$trial/.agents/skills" --apply
```

预览后目录应为空，应用后应有 6 个入口。单装时把组合参数替换为 cases.json 中的入口名，另分别验证 research-browser-session 和 research-evidence-crawl。可将单装链接指向的实体目录复制到全新项目里使用。三个 Python 命令仅使用标准库，从各自 Skill 的 scripts 目录加载随附模块。来源发现与素材清单各携带同一份记录读写规则，以便单独取走一个入口。

```sh
python3 -B -m unittest discover -s skills/research-topic-scout/scripts/tests
python3 -B -m unittest discover -s skills/research-source-search/scripts/tests
python3 -B -m unittest discover -s skills/research-orchestrator/scripts/tests
cmp skills/research-source-search/scripts/record_io.py skills/research-orchestrator/scripts/record_io.py
```

每题在新的临时项目中复制该题列出的输入文件，只安装 entry；标记 bundle 的题安装整组。从项目发现目录读入口，将 prompt 提供给执行宿主，expect 留给验收方。检查实际读取的节点、脚本退出状态、输出文件和来源定位。访问受阻题只核对模拟页面记录。使用示例地址的文件是离线资料，无需访问示例域名。

## 结果复核

- 查询规划产出 queries.jsonl，逐行核对主题、原始试验查询与可能推翻假设的查询。
- 来源发现生成 found.jsonl，核对 URL 去重、候选标记、摘要与正文的区别。
- 访问用例能从 A-17 交付单次观察，并指出 B-02 缺少什么材料才能恢复。
- 素材用例固定 as-of，检查 cards.json 的 48 小时边界、同源 URL、日期排除理由和待核验数量。
- 两个报告分别核对 E1–E4 的来源关系、样本边界、失败和未知状态，以及文中可回查的依据。
