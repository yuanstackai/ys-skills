# 画图评测

用[虚构纸船资料](fixtures/paper-boat.json)和[拼豆矩阵](fixtures/beads.json)执行[九个行为用例](cases.json)。生成文件另存到空目录，保留可编辑源、预览和实际渲染。插画、漫画和宠物参考需要图像生成工具。流程图可用 Draw.io 导出，静态数据图可用 Matplotlib，拼豆预览核验及宠物脚本使用 Pillow。漫画 PDF 导出使用 Node.js 24+ 或 Bun，并在漫画 Skill 目录安装 pdf-lib。图片转换选择已安装的 cwebp、sips、ImageMagick 或 Sharp。

## 安装和回归

在仓库根目录以空目录为目标运行 `python3 packages/scripts/link.py --bundle draw --into <目录> --apply`。对每个入口另用一个空目录，把 `--bundle draw` 换为入口全名。单独安装编排时核实它能提示所选节点尚未安装。

```sh
python3 -m unittest discover -s skills/draw-bead-pattern/tests
python3 -m unittest discover -s skills/draw-codex-pet/tests
python3 -m unittest discover -s skills/draw-vector-asset/tests
node --test skills/draw-vector-asset/tests/preview.test.mjs
node --test skills/draw-image-compress/scripts/main.test.mjs
```

完整转换回归需 cwebp，macOS 上还会测试 sips。验收时记录实际渲染器、可回读文件和缺失项。宿主安装宠物和真实平台发布均不在这些用例内。
