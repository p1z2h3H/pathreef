# PathReef

在检出前查出 Windows 或 macOS 上可能冲突的文件名。即使 `git clone` 已下载对象却无法检出，也能直接检查 Git 树。

[在线试用](https://p1z2h3h.github.io/pathreef/?lang=zh) · [English](README.md) · [下载版本](https://github.com/p1z2h3H/pathreef/releases/latest)

[![PathReef 示例界面](assets/preview.zh-CN.png)](https://p1z2h3h.github.io/pathreef/?lang=zh)

## 先体验

[Git 克隆成功，为什么 Windows 检出失败？](https://p1z2h3h.github.io/pathreef/checkout-failed/zh.html) 对比七个文件改名前后的结果，再按步骤检查本地 Git 树。

[在本机复现三次检出](examples/README.zh-CN.md)。删掉文件名里的一个 `?` 后，Windows 上的克隆成功了，但 Git 里的两个目录在磁盘上只剩一个。用 Git 和 Python 就能对照 `HEAD` 和磁盘上的路径。

网页支持粘贴路径、选择文件夹、检查 ZIP 和查询公开 GitHub 仓库。展开问题即可查看修复建议。看起来相同的 Unicode 名称会显示码位差异。

**Windows 无法解压，或者 GitHub API 被限流？** 在仓库页面点击 **Code → Download ZIP**，再用网页上的 **ZIP** 按钮选择压缩包。程序在本地读取 ZIP 中央目录中的名称，不解压文件。命令行也能运行 `pathreef --zip project.zip --explain`。

## 已有项目只查新增问题

在[网页版](https://p1z2h3h.github.io/pathreef/?lang=zh)载入原来的路径列表，点 **设为基准**，再编辑路径或载入第二份列表。报告和导出文件只显示新增问题。展开一条冲突，点任意一侧的行号就能选中对应的原始路径。点 **结束对比** 恢复完整结果。清空、载入示例或刷新页面都会丢弃保存在当前标签页内存中的基准。

![对比时隐藏已有的 CON.toml 问题，定位第 3 行和第 6 行的目录及文件冲突](assets/comparison.zh.png)

例如仓库中已有 `Data/report.csv`，这次新增了 `data/REPORT.csv`。在不区分大小写的目录中，两个目录会合并，里面的两个文件也会指向同一路径。只看新增的文件会漏掉这两项风险。

```sh
# 暂存区与当前提交对比
pathreef --index --base HEAD --explain

# 对比本地已有的两个 Git 版本，不切换分支
pathreef --ref HEAD --base origin/main --json
```

只指定 `--base` 时默认检查 HEAD。两侧使用相同的平台和长度设置。普通问题按类型和原始路径匹配，冲突双方都曾在基准中发生同名冲突时才会隐藏。已修复的问题不再列出，JSON 仍是数组。找不到基准版本会返回退出码 2。

## 安装和使用

需要 Python 3.10 及以上版本。命令行只依赖标准库，Git 模式另需 Git。

```sh
python -m pip install git+https://github.com/p1z2h3H/pathreef.git
pathreef --demo --explain
```

也可以直接下载 [pathreef.py](https://github.com/p1z2h3H/pathreef/releases/latest/download/pathreef.py)，运行 `python pathreef.py --demo`。示例故意包含 6 个问题，返回码为 1。

如果已知某个仓库可能无法在 Windows 检出，可以先跳过检出。将下方的 `<url>` 换成仓库地址。

```sh
git clone --no-checkout --filter=blob:none <url> project
pathreef project --ref HEAD --target windows --explain
```

| 使用场景 | 命令 |
| --- | --- |
| 读取某个提交、标签或裸仓库 | `pathreef ./project --ref HEAD` |
| 提交前检查整个 Git 索引 | `pathreef --index` |
| 检查本地目录，包括未跟踪和已忽略文件 | `pathreef ./folder` |
| 检查包含换行符的文件名 | `git ls-files -z \| pathreef --stdin -z` |
| 计算目标路径长度 | `pathreef --ref HEAD --prefix 'C:\work\project' --limit 240` |
| 输出结构化报告 | `pathreef --ref HEAD --json` |
| 输出适合贴在 Issue 中的报告 | `pathreef --ref HEAD --markdown > paths.md` |

返回码 **0** 表示未发现问题，**1** 表示有警告或目录不可读，**2** 表示输入无效或无法读取来源。工具不会给文件改名。

## 在代码合并前检查

GitHub Actions 用户可在检出仓库后添加 `- uses: p1z2h3H/pathreef@v0.4.0`。默认检查本地 HEAD 的全部问题。若想只拦截拉取请求新增的问题，给 checkout 设置 `fetch-depth: 0` 并将 PathReef 的 `base` 设为 `${{ github.event.pull_request.base.sha }}`。运行环境需有 Git、Bash 和 Python 3.10+。可参考[完整工作流示例](README.md#catch-conflicts-in-a-pull-request)。

使用 pre-commit 时可在项目的 `.pre-commit-config.yaml` 引入下面的配置。检查范围是整个 Git 索引，因此新增文件与未修改文件之间的冲突也能被发现。

```yaml
repos:
  - repo: https://github.com/p1z2h3H/pathreef
    rev: v0.4.0
    hooks:
      - id: pathreef
```

## 检测范围与限制

- ZIP 检查还会报告同一路径下的重复文件，以及文件与目录重名。例如 `src` 和 `src/main.py` 无法同时解压，而 `src/` 和 `src/main.py` 可以。编辑 ZIP 路径列表时请保留目录末尾的 `/`，清空列表可返回普通粘贴模式。
- 浏览器支持普通单卷 ZIP32 中的 ASCII 或带 UTF-8 标记的文件名。ZIP64、旧编码或含换行符的路径建议使用 Python 版。计算长度时包含压缩包的顶层目录。本工具只检查名称，不能判断压缩包内容或解压操作是否安全。

- 默认的 `portable` 会检查大小写和 Unicode 规范化冲突、Windows 保留设备名、非法字符、尾部空格或点、超过 255 个 UTF-16 单元的单个名称，以及超过预算的完整路径。默认 240 是预警值，具体上限取决于文件系统和软件配置。
- `--target windows` 不合并仅 NFC 写法不同的名称。`--target macos` 只检查大小写和 Unicode 规范化冲突等通用问题。浏览器的 Unicode 大小写折叠是近似实现，特殊文字或非 UTF-8 文件名建议使用 Python 版。
- Git 模式读取整个仓库的名字，包含隐含的父目录，不会递归扫描子模块。目录模式跳过 `.git`，不跟随指向目录的符号链接。浏览器文件夹选择器可能看不到空目录。
- 粘贴路径或选择文件夹时，检查在浏览器本地完成。只有点击 GitHub 查询才会向 `api.github.com` 发送公开仓库名。遇到限流、目录树过大或需要检查私有仓库时，请使用命令行。报告中有路径，分享前请检查。
- 克隆后可直接打开 `docs/index.html` 离线使用本地功能。开发验证可运行 `python -m unittest -v` 和 `node --test tests/*.test.mjs`。

[MIT 许可证](LICENSE) · 同作者的 [PromptParcel](https://github.com/p1z2h3H/promptparcel) 可以把源码打包成适合大模型输入的 Markdown。
