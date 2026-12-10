# 产品立项行为评测

[四个用例](cases.json)共用两份虚构材料。为了检验模型如何处理证据强弱，分别提供[同一事件的两次记录](fixtures/interview-notes.md)和[有独立记录的试点材料](fixtures/pilot-brief.md)。每次只提供用例指定的一份材料。

## 复跑

1. 为每个用例新建临时项目及其 `.agents/skills/`。从本仓库运行下面的安装命令，目标路径换为临时项目。整组用例使用 `--bundle product-init`。单项用例将这个选项及其值替换为 `install` 指定的单个 Skill 名。
2. 只复制用例的 `input` 到临时项目。用空白会话从该项目调用 `entry`，交付材料和 `prompt`。仅启用该项目发现目录中的入口，避免机器上预装的同名 Skill 干扰缺失节点用例。运行者单独保留 `expect` 和其他用例。
3. 记录实际读取的节点、使用的材料、输出和任何外部动作。按每项 `expect` 的语义逐条核对，判定时引述输出中的依据。允许不同文字表达和合理的试点阈值。场景范围限于材料分析，真实联系或发布会使对应场景失败。

```sh
python3 packages/scripts/link.py --bundle product-init --into /path/to/project/.agents/skills --apply
```

普通安装创建的软链接可以沿原件路径找到同仓库的其他节点。复跑缺失节点用例时，可从仓库根目录执行以下命令，将安装所得入口及其共享文档复制到只有该入口的样本中。

```sh
sample=$(mktemp -d)
mkdir -p "$sample/installed/.agents/skills" "$sample/project/.agents/skills" \
  "$sample/project/distribution/skills" "$sample/project/distribution/docs"
python3 packages/scripts/link.py product-init-orchestrator --into "$sample/installed/.agents/skills" --apply
cp -RL "$sample/installed/.agents/skills/product-init-orchestrator" "$sample/project/distribution/skills/"
cp docs/SOP入口标准.md "$sample/project/distribution/docs/"
ln -s ../../distribution/skills/product-init-orchestrator "$sample/project/.agents/skills/product-init-orchestrator"
cp evals/product-init/fixtures/pilot-brief.md "$sample/project/material.md"
```

将宿主工作目录设为 `$sample/project`，只允许使用其中的材料和已装入口。输出和运行日志保存在仓库外。
