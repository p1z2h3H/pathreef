# pathreef

Catch cross-platform filename conflicts before a Windows checkout.

在 Linux 或 WSL 中提前检查跨平台文件名冲突，默认只读。

## Quick start

Python 3.10+ · standard library only · MIT

```sh
git clone https://github.com/p1z2h3H/pathreef.git
cd pathreef
python3 pathreef.py .
python3 pathreef.py ./src --limit 200 --json
```

```text
collision 'readme.md' vs 'README.md'
device 'src/CON.txt'
```

## Behavior and limits

Scans the working tree including ignored files, skipping .git directories and avoiding directory symlink traversal. Flags reserved devices, forbidden characters, trailing dots/spaces and relative paths over 240 UTF-16 units by default. NFC plus case folding is a conservative heuristic. Filesystem rules and checkout prefixes vary. Run on the original filesystem before copying.

Exit 0 means clean, 1 means warnings (including unreadable directories), 2 means invalid arguments.

## Development

Run `python3 -m unittest -v`. Please include a minimal example with bug reports.
