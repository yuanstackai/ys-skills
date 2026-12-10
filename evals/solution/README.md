# 技术方案行为评测

[六个用例](cases.json)使用虚构展架、内存登记代码和虚构草稿。每题新建临时项目，只复制本题列出的 [fixtures](fixtures/) 文件。前四题分别单装指定叶子，第五题安装整组，第六题单装编排入口。向执行者提供 prompt，将 expect 留给验收方。

从仓库根运行安装与模板一致性检查，以及编排工具的单测：

```sh
python3 evals/solution/check_installation.py
python3 -B -m unittest discover -s skills/solution-orchestrator/scripts/tests
```

前五题向实际执行宿主提供临时项目中安装的入口，并核对其读取的 Skill、输出文件、代码定位与变更范围。用编排入口的结构校验器分别检查默认四章和用户三章格式。第六题可以直接运行下面的复现实验，脚本只在临时目录内写入合成角色回执并尝试交付。

```sh
python3 evals/solution/check_stale_review.py
```
