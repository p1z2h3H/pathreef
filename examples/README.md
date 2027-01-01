# The checkout succeeded. Where did the second directory go?

[中文](README.zh-CN.md) · [Experiment source](checkout.py) · [PathReef](../README.md)

On a case-insensitive Windows directory, two files with different names can survive a checkout while their parent directories merge. Here's what Git for Windows 2.55.0.windows.3 wrote in the second run.

| Git tree | Files on disk |
| --- | --- |
| `Data/raw.csv` | `Data/raw.csv` |
| `data/report.csv` | `Data/report.csv` |
| `docs/plan.md` | `docs/plan.md` |

All three files were there. A program that enumerates the two input directories now sees just one. On a case-sensitive WSL filesystem, Git 2.43.0 kept the two directories separate.

## Run the experiment

From the root of a local PathReef checkout, use Python 3.10+ and Git 2.28+ on your PATH. No packages or network access required.

```sh
python examples/checkout.py
```

On Ubuntu use `python3` if needed. Run it once in each environment to compare. The script uses the Git executable on your PATH and the filesystem of Python's temporary directory. A WSL directory and a mounted Windows drive can behave differently.

The script creates three temporary bare repositories with `git mktree -z`, then clones each into its own empty folder. This lets Windows users reproduce the issue without creating an illegal filename by hand. Each run prints the clone exit code, committed paths, files on disk and PathReef's Windows checks for both sources. Temporary repositories are removed on exit.

| Change in the fixture | Windows clone exit | WSL clone exit | Windows warnings from HEAD |
| --- | ---: | ---: | --- |
| Start with `docs/plan?.md`, `Data/raw.csv` and `data/report.csv` | 128 | 0 | Invalid character and directory collision |
| Rename `plan?.md` to `plan.md` | 0 | 0 | Directory collision |
| Also use `Data/report.csv` | 0 | 0 | None |

The first run deliberately triggers `invalid path` on Windows. In our test the worktree was empty, but the commit was readable. Git versions, filesystems and directory settings can change the outcome. The case collision is a portability warning, not a prediction that Git will fail.

## Check a repository of your own

After a failed checkout, open the clone directory. Inspect the commit with Git alone.

```sh
git ls-tree -r --name-only HEAD
```

If PathReef is installed, check that same tree and get suggested fixes.

```sh
pathreef --ref HEAD --target windows --explain
```

This reads filenames without writing files. In a script that processes arbitrary names, use `git ls-tree -rz --name-only HEAD` and split on NUL. Comparing only lowercased complete paths misses this example because `raw.csv` and `report.csv` are different. Check sibling names at every level.

If the two directories are meant to stay separate, choose distinct names such as `raw-data` and `reports`. The final fixture assumes the opposite and deliberately puts both CSVs under one spelling.
