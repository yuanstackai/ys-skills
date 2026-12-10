# ys-skills

面向 Agent Skills 的管理工具集，提供查询、候选判断、证据提取、编写、审查和按需安装。

## 首版内容

| Skill | 用途 |
| --- | --- |
| [skills-orchestrator](skills/skills-orchestrator/SKILL.md) | 组织查询、绑定、编写、审查和退役 |
| [skills-candidates](skills/skills-candidates/SKILL.md) | 判断复用、修改或新建，以及适用载体 |
| [skills-evidence](skills/skills-evidence/SKILL.md) | 从明确授权的材料整理脱敏证据和晋升建议 |
| [skills-authoring](skills/skills-authoring/SKILL.md) | 编写、修改和迁移 Skill 原件 |
| [skills-audit](skills/skills-audit/SKILL.md) | 审查触发、资源、调用链和验收边界 |

## 安装

需要 Python 3.10 或更新版本。进入仓库根目录，执行以下命令。对于支持 `.agents/skills` 的宿主，从项目发现目录开始验证。

```sh
python3 -m pip install -r packages/scripts/requirements-quality.txt
python3 packages/scripts/doctor.py
python3 packages/scripts/list.py --bundle skills

mkdir -p /path/to/project/.agents/skills
python3 packages/scripts/link.py --bundle skills --into /path/to/project/.agents/skills
python3 packages/scripts/link.py --bundle skills --into /path/to/project/.agents/skills --apply
```

`link.py` 默认预览。指定 `--apply` 才写入相对软链接，遇到同名冲突会报错。也可以指定一个 Skill 名称。安装后由宿主确认发现结果。

## 验证

```sh
python3 packages/scripts/doctor.py
python3 packages/scripts/render_categories.py --check
python3 -m unittest discover -s skills/skills-evidence/tests
```

会话证据提取必须显式指定已获授权的数据源和范围。将任何导出保存到仓库之外。详情见 [Skills 维护规范](docs/维护规范.md)。

## 许可证

本项目使用 [Apache-2.0](LICENSE) 许可证。
