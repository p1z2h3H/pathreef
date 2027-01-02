# PathReef

**Find filenames that break Windows or macOS checkout, even when you can't check out the repo.**

[Try the live checker](https://p1z2h3h.github.io/pathreef/) · [简体中文](README.zh-CN.md) · [Download](https://github.com/p1z2h3H/pathreef/releases/latest) · [Tests](https://github.com/p1z2h3H/pathreef/actions/workflows/test.yml)

<a href="https://p1z2h3h.github.io/pathreef/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/preview.png">
    <img src="assets/demo.gif" alt="PathReef shows two spellings of a filename, colliding directories, a reserved device and a trailing dot" width="100%">
  </picture>
</a>

Git stores names that some filesystems cannot represent. A Linux teammate can commit `Data/foo.csv` and `data/bar.csv` without noticing that the directories may merge elsewhere. PathReef looks at the **actual names in Git**, including parent directories. No checkout, file changes or repository upload required.

## Quick start

[Git clone succeeded, but checkout failed on Windows?](https://p1z2h3h.github.io/pathreef/checkout-failed/) Switch platforms, compare proposed filenames and inspect a tree without checking out files.

[Reproduce three local checkouts](examples/README.md) with Git and Python. Removing a single `?` made the Windows clone succeed, but two differently named directories still became one. See the paths in `HEAD` next to the paths on disk.

**No Git installation?** On GitHub choose **Code → Download ZIP**. In the [checker](https://p1z2h3h.github.io/pathreef/) choose **ZIP** and select the archive. PathReef reads names locally from the central directory. This works even if Windows refuses to extract the archive or the GitHub API rate limit has been reached.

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

## Catch new problems in an existing project

You can adopt PathReef even if your repository already has warnings. In the [browser](https://p1z2h3h.github.io/pathreef/), load a list and choose **Set baseline**. Edit the list or load a second one. The report and exports show only new findings. Open a collision and select either line number to jump to the source. **End comparison** restores the full report. Clear, Load example and reload also discard the in-memory baseline.

![An old CON.toml warning is hidden while a new directory collision and its file collision are shown](assets/comparison.en.png)

In this example `Data/report.csv` was already tracked. Adding `data/REPORT.csv` causes a directory collision and puts two files at the same effective path. Scanning just the added file would miss both.

```sh
# Staged names compared with the latest commit
pathreef --index --base HEAD --explain

# Compare two local Git trees without switching branches
pathreef --ref HEAD --base origin/main --json
```

Both sides use the same platform and path budget. Ordinary warnings match by kind and exact path. For collisions, both spellings must already have conflicted for the warning to be hidden. Renaming a problematic file to a different problematic name therefore counts as a new finding. Fixed issues are omitted. The JSON format stays an array. A missing revision exits with code 2.

## Pick a source

| What to inspect | Command |
| --- | --- |
| A commit, tag or bare repository | `pathreef ./project --ref HEAD` |
| An archive before extraction | `pathreef --zip project.zip --explain` |
| The full Git index, before committing | `pathreef --index --target windows` |
| New findings in HEAD relative to another commit | `pathreef --base origin/main` |
| Local files, including untracked and ignored files | `pathreef ./folder` |
| A stream of names, including embedded newlines | `git ls-files -z \| pathreef --stdin -z` |
| A destination path budget | `pathreef --ref HEAD --prefix 'C:\work\project' --limit 240` |
| Machine-readable findings | `pathreef --ref HEAD --json` |
| A report for an issue | `pathreef --ref HEAD --markdown > paths.md` |

Exit codes are **0** for no findings, **1** for warnings including unreadable directories and **2** for invalid arguments or an unavailable source. Set `--explain` for suggested fixes. The scanner never renames files.

## Catch conflicts in a pull request

Add the following to `.github/workflows/paths.yml`. This checks the pull request merge tree against the base commit. Fetch enough history to include both revisions. Omit the `base` input to fail on all warnings. Use a runner with Git, Bash and Python 3.10+.

```yaml
name: Portable filenames
on: [pull_request]
permissions:
  contents: read
jobs:
  paths:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          persist-credentials: false
          fetch-depth: 0
      - uses: p1z2h3H/pathreef@v0.4.0
        with:
          target: portable
          base: ${{ github.event.pull_request.base.sha }}
```

For [pre-commit](https://pre-commit.com/), add this repository to `.pre-commit-config.yaml`. The hook checks the whole index, so it can spot conflicts with unchanged files.

```yaml
repos:
  - repo: https://github.com/p1z2h3H/pathreef
    rev: v0.4.0
    hooks:
      - id: pathreef
```

## How it works

* ZIP checks flag repeated file entries and files that would also have to be directories, such as `src` alongside `src/main.py`. A directory marker like `src/` alongside `src/main.py` is fine. While editing a ZIP list, keep the trailing slash on folders. Clear the list to return to regular input.
* The browser reads standard single-disk ZIP32 directories with ASCII or UTF-8-flagged names. It reports unsupported or oversized archives. For ZIP64, legacy encodings or paths containing line breaks use the Python CLI. The scanner keeps any top-level archive directory in the path length calculation. It checks names only, without validating archive contents or extraction safety.

* `--ref` uses `git ls-tree -rz`, so a checkout failure is no obstacle. `--index` reads the Git index, including unchanged tracked files. Both inspect the entire repository, even when invoked below its root. Submodule contents are not traversed.
* `--target windows` checks case-folded siblings, reserved DOS devices, invalid punctuation and control characters, trailing dots or spaces, 255-unit components and the configured relative path budget. Lengths count UTF-16 units, including the optional prefix and separator. The default warning threshold is 240. OS limits vary.
* `--target macos` estimates case-insensitive and canonically equivalent names with NFC and case folding. The default `portable` combines these checks with Windows rules. Exact behavior depends on the volume, OS and Git settings. The browser approximates Unicode folding. Prefer the Python CLI for unusual scripts or non-UTF-8 names.
* Local directory scans skip `.git` and do not follow directory symlinks. Browser folder pickers expose files, so empty or inaccessible folders can be absent. A pasted list expects one slash-separated relative path per line. Use the CLI's `-z` option for line breaks in names.

### Browser privacy

The [web app](https://p1z2h3h.github.io/pathreef/) works from `docs/index.html` offline. Pasted paths and folder names stay in the tab. Selecting **GitHub → Scan** asks `api.github.com` for a public repository's default branch tree. It sends only the repository identifier, without tokens or cookies. Large or truncated trees and API rate limits are reported instead of returning a false clean result. For private or large repos use the CLI. Review reports for sensitive filenames before sharing.

## Contributing

Run `python -m unittest -v` and `node --test tests/*.test.mjs` (Node 22+). With Playwright for Python and Chromium installed, `python tests/browser.py` also checks local imports, the report, language switching, responsive layout and a simulated GitHub response. For new filesystem cases, please include a minimal list of paths, target OS and the expected behavior.

[MIT](LICENSE) · Another local tool from the same author: [PromptParcel](https://github.com/p1z2h3H/promptparcel) packs selected source files for LLMs.
