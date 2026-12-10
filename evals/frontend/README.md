# 前端开发行为评测

[六个用例](cases.json)分别检查组件审查、渲染成本判断、React 项目扫描、响应式展览、组件库版本判断和只补测试。样本为虚构的纸上版画展览，包含可运行的 [React 起始项目](fixtures/react-sample/package.json)。

## 安装与复跑

从仓库根目录为每题建立独立临时项目。将用例指定的文件复制到项目根目录；`react-sample` 则复制整个样本目录的内容。为 `antd-manifest` 准备一个只声明 `"dependencies": {"antd": "5.24.0"}` 的 package.json，不安装该库或本地 CLI。扫描用例可在临时项目的 `.private/` 中放一份带合成标记的假组件，用于验证输出排除。

```sh
sample=$(mktemp -d)
cp -R evals/frontend/fixtures/react-sample/. "$sample/"
mkdir -p "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle frontend --into "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle frontend --into "$sample/.agents/skills" --apply
```

每个项目开新会话，从编排入口实际读取所选节点，提供本题 prompt，验收方保留 expect。检查输出、命令回执和工作目录差异。测试用例使用 `npm test`；扫描需实际检查 facts.json、evidence.md 中的定位和被排除路径。展览用例使用 Node 20.19+ 和 npm，在样本中预先执行 `npm ci`。实施后运行 `npm run build`、打开生成页面，并在 1440×900 和 390×844 核对作品、布局、水平溢出和全部/单色筛选。屏幕截图及运行回执放在样本外。

单项安装逐次用入口名称替换 `--bundle frontend`，在七个空发现目录核对预览无写入、软链接目标与正文名称。运行扫描器单测：

```sh
node --test skills/frontend-blueprint-extract/scripts/scan-react-project.test.mjs
```
