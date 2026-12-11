# ys-skills 开发指南

本仓库维护公开的 Agent Skills。先从 [README](README.md) 查找对应能力和安装方式。

- 修改 Skill 时，编辑 `skills/<name>/` 下的原件。新增、改名或调整调用关系时，按[维护规范](docs/维护规范.md)同步受影响的分类、安装组合和引用。
- 修改编排入口时，按 [SOP 入口标准](docs/SOP入口标准.md)核对它调用的独立 Skill。
- 从仓库根目录运行 `.venv/bin/python packages/scripts/test.py`。依赖安装和行为评测的范围见 [README 的验证说明](README.md#验证)。
- 测试和示例使用合成数据。真实凭据、原始会话和私有项目路径留在仓库外。提交或推送前确认用户授权覆盖本次改动。
