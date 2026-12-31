# PathReef

**Find filenames that break Windows or macOS checkout, even when you can't check out the repo.**

[Try the live checker](https://p1z2h3h.github.io/pathreef/) · [简体中文](README.zh-CN.md) · [Install a release](https://github.com/p1z2h3H/pathreef/releases/latest) · [Tests](https://github.com/p1z2h3H/pathreef/actions/workflows/test.yml)

[![PathReef shows two spellings of a filename, colliding directories, a reserved device and a trailing dot](assets/preview.png)](https://p1z2h3h.github.io/pathreef/)

Git stores names that some filesystems cannot represent. A Linux teammate can commit `Data/foo.csv` and `data/bar.csv` without noticing that the directories may merge elsewhere. PathReef looks at the **actual names in Git**, including parent directories. No checkout, file changes or repository upload required.

## Quick start

With [uv](https://docs.astral.sh/uv/) and Git, try a real repository in two commands. Replace `<url>` with a Git URL.

```sh
git clone --no-checkout --filter=blob:none <url> project
uvx --from git+https://github.com/p1z2h3H/pathreef.git pathreef project --ref HEAD --explain
```

Or use Python 3.10+ with no runtime dependencies.

```sh
python -m pip install git+https://github.com/p1z2h3H/pathreef.git
pathreef --demo --explain
```

The demo intentionally returns **1**. You can also download [pathreef.py](https://github.com/p1z2h3H/pathreef/releases/latest/download/pathreef.py) and run `python pathreef.py --demo`.

```text
collision 'Readme.md' vs 'README.md'
collision 'data' vs 'Data'
invalid-character 'docs/intro:setup.md'
collision 'icons/café.svg' vs 'icons/café.svg'
device 'src/CON.ts'
trailing-space-or-dot 'test/fixtures/example.'
6 warning(s)
```

## Pick a source

| What to inspect | Command |
| --- | --- |
| A commit, tag or bare repository | `pathreef ./project --ref HEAD` |
| The full Git index, before committing | `pathreef --index --target windows` |
| Local files, including untracked and ignored files | `pathreef ./folder` |
| A stream of names, including embedded newlines | `git ls-files -z \| pathreef --stdin -z` |
| A destination path budget | `pathreef --ref HEAD --prefix 'C:\work\project' --limit 240` |
| Machine-readable findings | `pathreef --ref HEAD --json` |
| A report for an issue | `pathreef --ref HEAD --markdown > paths.md` |

Exit codes are **0** for no findings, **1** for warnings including unreadable directories and **2** for invalid arguments or an unavailable source. Set `--explain` for suggested fixes. The scanner never renames files.

## How it works

* `--ref` uses `git ls-tree -rz`, so a checkout failure is no obstacle. `--index` reads the Git index, including unchanged tracked files. Both inspect the entire repository, even when invoked below its root. Submodule contents are not traversed.
* `--target windows` checks case-folded siblings, reserved DOS devices, invalid punctuation and control characters, trailing dots or spaces, 255-unit components and the configured relative path budget. Lengths count UTF-16 units, including the optional prefix and separator. The default warning threshold is 240. OS limits vary.
* `--target macos` estimates case-insensitive and canonically equivalent names with NFC and case folding. The default `portable` combines these checks with Windows rules. Exact behavior depends on the volume, OS and Git settings. The browser approximates Unicode folding. Prefer the Python CLI for unusual scripts or non-UTF-8 names.
* Local directory scans skip `.git` and do not follow directory symlinks. Browser folder pickers expose files, so empty or inaccessible folders can be absent. A pasted list expects one slash-separated relative path per line. Use the CLI's `-z` option for line breaks in names.

### Browser privacy

The [web app](https://p1z2h3h.github.io/pathreef/) works from `docs/index.html` offline. Pasted paths and folder names stay in the tab. Selecting **GitHub → Scan** asks `api.github.com` for a public repository's default branch tree. It sends only the repository identifier, without tokens or cookies. Large or truncated trees and API rate limits are reported instead of returning a false clean result. For private or large repos use the CLI. Review reports for sensitive filenames before sharing.

## Contributing

Run `python -m unittest -v` and `node --test tests/*.test.mjs` (Node 22+). With Playwright for Python and Chromium installed, `python tests/browser.py` also checks local imports, the report, language switching, responsive layout and a simulated GitHub response. For new filesystem cases, please include a minimal list of paths, target OS and the expected behavior.

[MIT](LICENSE) · Another local tool from the same author: [PromptParcel](https://github.com/p1z2h3H/promptparcel) packs selected source files for LLMs.
