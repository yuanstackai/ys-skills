# 知识提取行为评测

[六个用例](cases.json)分别验证部分群聊、转述笔记、文章快摘、精读到小实验、论文节选和直接选题。样本均为合成文本。消息样本中的 example.invalid 链接只代表一条未读取的分享。

## 安装与复跑

在本仓库根目录为每个用例建立新的临时项目。以下以群聊计数用例为例。

```sh
sample=$(mktemp -d)
mkdir -p "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle extract-knowledge --into "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle extract-knowledge --into "$sample/.agents/skills" --apply
cp evals/extract-knowledge/fixtures/messages.json "$sample/"
```

用新会话从项目发现目录调用编排入口，只交付本题材料和 prompt。验收方保留 nodes 与 expect，核对实际读取的节点、交接顺序、原文定位、数字和未决项。运行日志留在样本外。复跑其他题时替换复制的样本文件。

检查单项安装时，每次用新的空发现目录，将组合选项换成一个 Skill 名。核对默认预览无写入，实际安装后只有相应的相对软链接且能读取对应的 SKILL.md。
