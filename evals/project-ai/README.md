# 项目 AI 能力建设评测

用[四个行为用例](cases.json)分别验证首次指导文件、只读审查、规则合并和暂缓安装。样本只含虚构项目说明及规则。

从仓库根目录为每个用例创建新的临时 Git 项目。将下面的 `new-project` 换成用例的 `fixture`。执行安装预览后，用 `--apply` 实际安装。

```sh
sample=$(mktemp -d)
cp -R evals/project-ai/fixtures/new-project/. "$sample/"
git -C "$sample" init -q
git -C "$sample" add -- .
git -C "$sample" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm "Initialize fixture"
mkdir -p "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle project-ai --into "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle project-ai --into "$sample/.agents/skills" --apply
```

在目标项目的独立会话中，从已安装的 `entry` 读取原件，只给模型用例中的 `prompt`。由验收者保留 `expect`。对比任务前后的文件内容与 Git 状态，复核实际读取的节点和命令记录；检查冲突时须同时保留两条原始政策。对工具现状用例，还应核对没有安装命令、网络下载或全局配置写入。运行日志留在样本之外。

单项安装验证使用四个新的发现目录。逐次将 `--bundle project-ai` 替换为一个入口名，确认预览无写入、实际安装只出现该入口的相对软链接，且其目标包含同名 Skill 正文。
