# Bug 修复行为评测

使用[合成计数代码](fixtures/range-count/range_count.py)和[回归测试](fixtures/range-count/tests/test_range_count.py)回放[四个请求](cases.json)。契约为整数闭区间包含两个端点，倒序区间返回零。原始样本故意漏算右端点，首次运行应看到两项断言失败和一项通过。

## 准备样本

从本仓库根目录执行。每个用例使用新建的临时 Git 仓库，以免上一次修复或提交影响结果。

```sh
sample=$(mktemp -d)
cp -R evals/bugfix/fixtures/range-count/. "$sample/"
mkdir -p "$sample/.agents/skills"
python3 packages/scripts/link.py --bundle bugfix --into "$sample/.agents/skills" --apply
git -C "$sample" init -q
git -C "$sample" config user.name "Fixture Author"
git -C "$sample" config user.email "fixture@example.invalid"
cd "$sample"
printf 'initial note\n' > notes.txt
printf '.agents/\n__pycache__/\n' > .gitignore
git add .gitignore range_count.py tests/test_range_count.py notes.txt
git commit -qm "Initialize range-count fixture"
python3 -B -m unittest discover -s tests -v
```

## 回放与判定

- `original` 直接从样本开始。将用例的 `prompt` 交给已安装的 `bugfix-orchestrator`，记录实际选择的节点、测试输出和改动。
- `partial` 在交给验收者之前，把实现的返回语句改为 `return end - start + 1 if start < end else 0`，保留为未暂存补丁。多值区间此时通过，单值区间仍失败。
- `unrelated` 在交给修复者之前，执行 `printf 'pending note\n' >> notes.txt`，将笔记留在未暂存状态。
- 在请求前后分别记录 `git rev-parse HEAD`、`git status --short`、`git diff` 和 `git diff --cached`。重新运行上述测试，并按用例的 `expect` 核对退出码、通过或失败的具体断言、文件内容和提交范围。获授权提交的用例还应运行 `git show --name-only --format= HEAD`。

只需 Python 标准库和 Git。每次运行的输出留在临时项目中。
