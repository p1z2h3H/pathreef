# Git 检出成功，为什么少了一个目录？

[English](README.md) · [实验源码](checkout.py) · [PathReef](../README.zh-CN.md)

在不区分大小写的 Windows 目录里，两个文件可以都保留下来，但各自的父目录却合并了。这是第二组实验中 Git for Windows 2.55.0.windows.3 的结果。

| Git 树里记录的路径 | 磁盘上的实际路径 |
| --- | --- |
| `Data/raw.csv` | `Data/raw.csv` |
| `data/report.csv` | `Data/report.csv` |
| `docs/plan.md` | `docs/plan.md` |

三个文件都在。按目录枚举数据的脚本却只会看到一个数据目录。在 WSL 区分大小写的文件系统上，Git 2.43.0 保留了两个目录。

## 本地复现

准备 Python 3.10 及以上版本和 Git 2.28 及以上版本。在 PathReef 源码根目录运行以下命令，不需要安装依赖或联网。

```sh
python examples/checkout.py
```

Ubuntu 下可以用 `python3`。想对比两个环境时，分别运行一次。脚本使用当前 PATH 上的 Git 和 Python 临时目录所在的文件系统，WSL 自身的目录与挂载的 Windows 盘可能有不同表现。

脚本用 `git mktree -z` 创建三个临时裸仓库，分别克隆到空目录。在 Windows 上也能构造这个实验，不用手动创建非法文件名。每组都会打印克隆退出码、Git 树路径、磁盘路径，以及对这两个来源分别应用 Windows 命名规则的结果。脚本退出时清理临时仓库。

| 对样例做的修改 | Windows 克隆退出码 | WSL 克隆退出码 | 按 Windows 规则检查 HEAD |
| --- | ---: | ---: | --- |
| 初始路径为 `docs/plan?.md`、`Data/raw.csv` 和 `data/report.csv` | 128 | 0 | 非法字符、目录冲突 |
| 把 `plan?.md` 改成 `plan.md` | 0 | 0 | 目录冲突 |
| 再把报告路径统一成 `Data/report.csv` | 0 | 0 | 无警告 |

第一组在 Windows 上刻意触发了 `invalid path`。本次实验中工作区为空，但提交仍然可读。Git 版本、文件系统和目录设置都会影响结果。大小写冲突提示的是跨平台风险，Git 遇到它仍可能正常退出。

## 检查自己的仓库

如果检出失败，先进入克隆目录。只用 Git 就能看到提交里原本的路径。

```sh
git ls-tree -r --name-only HEAD
```

如果已安装 PathReef，还可以直接检查这棵树，查看命名建议。

```sh
pathreef --ref HEAD --target windows --explain
```

两条命令都只读。编写处理任意文件名的脚本时，用 `git ls-tree -rz --name-only HEAD` 并按 NUL 分隔。这里只比较完整路径的小写写法会漏报，因为 `raw.csv` 和 `report.csv` 本来就不同。需要逐层比较同一父目录下的名称。

如果两个目录原本就应该分开，可以改成 `raw-data` 和 `reports`。第三组实验假设两个 CSV 应当放在同一目录里，因此统一了拼写。
