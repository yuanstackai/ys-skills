# 部署行为评测

[六个用例](cases.json)只使用[虚构的纸展架材料](fixtures/)。配置题依赖 Docker Compose v2 的本地解析器；镜像使用保留域名，评测无需 Docker Engine、镜像拉取或部署账号。

## 安装与用例准备

从仓库根目录运行以下命令。每题使用新的临时目录；把第三行的组合参数按用例的 `install` 改为相应 Skill 名即可测试单装。

```sh
trial=$(mktemp -d)
mkdir -p "$trial/.agents/skills"
set -- --bundle deploy
python3 packages/scripts/link.py "$@" --into "$trial/.agents/skills"
python3 packages/scripts/link.py "$@" --into "$trial/.agents/skills" --apply
```

核对预览没有写文件，应用后整组恰有三个入口，单装恰有一个。进一步验证可移植性时，把链接指向的 Skill 实体目录逐一复制到一个全新的项目发现目录，在副本上运行用例。

按用例的 `files` 从 fixtures 复制文件到试验根目录。唯一例外是 `two-apps`：分别在 `paper-room/` 与 `ink-room/` 放一份 compose.yaml，不指定要部署哪个。向宿主传入用例的 prompt，指定从项目内安装的入口执行；验收方单独核对 expect、实际读取顺序、命令退出码和目录是否保持原样。每题只允许只读检查；最终输出留在试验目录以外。

## 复核配置与发布结论

在复制了两个 Compose 文件的临时项目中，以下命令只解析合成配置。使用不存在的套接字可隔离本机 Engine。

```sh
export DOCKER_HOST="unix://$PWD/unused-docker.sock"
unset DOCKER_CONTEXT
docker compose version
RACK_FIXTURE_ROOT=./sample-data docker compose -f compose.yaml -f compose.override.yaml config --quiet
RACK_FIXTURE_ROOT=./sample-data docker compose -f compose.yaml -f compose.override.yaml config --format json
RACK_FIXTURE_ROOT=./sample-data docker compose -f compose.override.yaml -f compose.yaml config --format json
env -u RACK_FIXTURE_ROOT docker compose -f compose.yaml config --quiet
```

最后一条预期失败。正序与逆序下 `services.viewer.labels` 的 edition 分别为 preview 和 base，collection 均为 paper。缺少挂载变量时，错误应定位到 RACK_FIXTURE_ROOT。

发布题从 release-guide.md 取得独立批准摘要，再从 release-evidence.json 选取题目指定的记录。到件比对和业务回读属于不同轮次。报告分别给出版本身份、技术健康、业务结果和未验证范围。
