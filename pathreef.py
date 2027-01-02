#!/usr/bin/env python3
"""Check a Git tree, index or directory for filenames that break checkout."""

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

__version__ = "0.4.0"
DEVICE = re.compile(
    r"^(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³]) *(\.|$)", re.IGNORECASE
)
INVALID = re.compile(r'[\x00-\x1f<>:"/\\|?*]')
HINTS = {
    "collision": "Give one sibling a different spelling, beyond case or accents.",
    "duplicate-entry": "Keep only one file with this exact name when rebuilding the ZIP.",
    "file-directory": "Rename the file or move the directory and its contents to a different path.",
    "device": "Add a prefix before the reserved device name.",
    "invalid-character": "Replace control characters and Windows punctuation with a dash.",
    "trailing-space-or-dot": "Remove trailing dots and spaces.",
    "long-path": "Shorten the checkout root or a parent directory.",
    "long-component": "Shorten this component to 255 UTF-16 units or fewer.",
    "invalid-utf8": "Rename this entry using valid UTF-8 on the source filesystem.",
    "unsafe-path": "Supply a relative Git path without empty, dot or parent components.",
    "unreadable": "Check permissions and scan again.",
}
EXAMPLES = (
    "README.md",
    "Readme.md",
    "src/CON.ts",
    "docs/intro:setup.md",
    "data/Report.csv",
    "Data/export.csv",
    "icons/café.svg",
    "icons/cafe\u0301.svg",
    "test/fixtures/example.",
    "src/main.ts",
)


def units(text):
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def inspect_paths(paths, limit=240, target="portable", prefix="", *, archive=False):
    """Check slash-separated repository paths. Reconstruct implicit directories once."""
    windows = target != "macos"
    prefix_size = units(prefix.rstrip("/\\") + "/") if prefix else 0
    siblings = {}
    # Keep original paths for diagnostics but share a sibling table when two
    # spellings of a directory would lead to the same location on disk.
    canonical = {}
    issues = []

    def report(kind, path, **details):
        issues.append(dict(kind=kind, path=path, **details))

    # Only ZIP input distinguishes directory markers from files. A repeated line
    # in a pasted list, or a folder returned by os.walk, is not a duplicate file.
    files, directories = set(), set()
    if archive:
        duplicates = set()
        for entry in paths:
            if entry.endswith("/"):
                directories.add(entry[:-1])
            elif entry in files:
                duplicates.add(entry)
            else:
                files.add(entry)
        for path in sorted(duplicates):
            report("duplicate-entry", path)
        paths = files | directories

    for raw in sorted(set(paths)):
        parts = raw.split("/")
        if any(part in ("", ".", "..") for part in parts) or "\x00" in raw:
            report("unsafe-path", raw)
            continue
        parent = parent_key = ""
        for name in parts:
            path = parent + name
            if archive and path in files and (path != raw or path in directories):
                report("file-directory", path)
                files.remove(path)  # One warning even when several children share this parent.
            if path not in canonical:
                if any(0xD800 <= ord(c) <= 0xDFFF for c in name):
                    report("invalid-utf8", path)
                key = name.rstrip(" .") if windows else name
                key = key.casefold()
                if target != "windows":
                    key = unicodedata.normalize("NFC", key)
                first = siblings.setdefault((parent_key, key), path)
                canonical[path] = first
                if first != path:
                    report("collision", path, other=first)
                if windows:
                    if DEVICE.match(name):
                        report("device", path)
                    if INVALID.search(name):
                        report("invalid-character", path)
                    if name.endswith((" ", ".")):
                        report("trailing-space-or-dot", path)
                    if units(name) > 255:
                        report("long-component", path, units=units(name), limit=255)
                    length = prefix_size + units(path)
                    if length > limit:
                        report("long-path", path, units=length, limit=limit)
            parent_key = canonical[path]
            parent = path + "/"
    return issues


def new_findings(current, baseline):
    """Drop existing findings even if an alias group's first spelling was removed."""
    known = set()
    aliases = set()
    for item in baseline:
        if item["kind"] == "collision":
            aliases.update((item["path"], item["other"]))
        else:
            known.add((item["kind"], item["path"]))

    def is_new(item):
        # With fixed platform rules a path belongs to exactly one alias group.
        # A new spelling can sort first and therefore appear in "other".
        if item["kind"] == "collision":
            return item["path"] not in aliases or item["other"] not in aliases
        return (item["kind"], item["path"]) not in known

    return [item for item in current if is_new(item)]


def scan(root, limit=240, target="portable", prefix=""):
    failures = []

    def failed(error):
        failures.append({"kind": "unreadable", "path": os.path.relpath(error.filename, root)})

    def files():
        for folder, dirs, names in os.walk(root, onerror=failed, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d != ".git")
            # Keep names opaque. A name like a:b otherwise looks like a drive to ntpath.
            relative = os.path.relpath(folder, root).replace(os.sep, "/")
            base = "" if relative == "." else relative + "/"
            for name in dirs + names:
                if name != ".git":
                    yield base + name

    return inspect_paths(files(), limit, target, prefix) + failures


def git_paths(root, ref):
    """List tracked names, never checking out files or evaluating a shell string."""

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args],
            check=True,
            capture_output=True,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"},
        ).stdout

    if ref is None:
        data = git("ls-files", "--cached", "-z", "--full-name", "--", ":/")
    else:
        if not ref or ref.startswith("-"):
            raise ValueError("Expected a Git revision such as HEAD or a commit ID")
        tree = git("rev-parse", "--verify", "--end-of-options", ref + "^{tree}").strip()
        data = git("ls-tree", "-rz", "--full-tree", "--name-only", tree.decode("ascii"))
    return parse_paths(data, True)


def parse_paths(data, null=False):
    # Do not strip legitimate trailing spaces or split on Unicode line separators.
    if not null:
        data = data.replace(b"\r\n", b"\n")
    return [p.decode("utf-8", "surrogateescape") for p in data.split(b"\0" if null else b"\n") if p]


def describe(item):
    extra = ""
    if "other" in item:
        extra = f" vs {item['other']!r}"
    if "units" in item:
        extra = f" ({item['units']} > {item['limit']} UTF-16 units)"
    return f"{item['kind']} {item['path']!r}{extra}"


def markdown(issues, *, compared=False):
    summary = "new warning(s)" if compared else "warning(s)"
    lines = ["## PathReef", "", f"{len(issues)} {summary}", ""]
    for item in issues:
        # Keep arbitrary filenames (including backticks and HTML) inside indented code.
        lines.extend(["    " + describe(item), "", HINTS[item["kind"]], ""])
    return "\n".join(lines)


def zip_paths(archive):
    """Read the central directory only. Never extract or decompress member data."""
    try:
        with zipfile.ZipFile(archive) as source:
            return [entry.orig_filename for entry in source.infolist()]
    except (zipfile.BadZipFile, NotImplementedError, UnicodeError) as error:
        raise ValueError("Cannot read the ZIP central directory or its filenames") from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root",
        nargs="?",
        default=Path("."),
        type=Path,
        help="Directory or Git repository (default: current directory)",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--ref", metavar="REV", help="Inspect a Git tree, even without a checkout")
    source.add_argument("--index", action="store_true", help="Inspect the full Git index")
    source.add_argument(
        "--zip", type=Path, metavar="ARCHIVE", help="Check ZIP names without extracting anything"
    )
    source.add_argument("--stdin", action="store_true", help="Read relative paths from stdin")
    source.add_argument("--demo", action="store_true", help="Try built-in examples")
    parser.add_argument(
        "--base",
        metavar="REV",
        help="Report only findings added since this Git tree (compare HEAD, --ref or --index)",
    )
    parser.add_argument("-z", "--null", action="store_true", help="Read NUL-separated --stdin")
    parser.add_argument("--target", choices=("portable", "windows", "macos"), default="portable")
    parser.add_argument(
        "--limit", type=int, default=240, help="Windows path budget in UTF-16 units"
    )
    parser.add_argument(
        "--prefix", default="", help="Planned checkout directory, e.g. C:\\work\\repo"
    )
    fmt = parser.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="Print a JSON array")
    fmt.add_argument("--markdown", action="store_true", help="Print a Markdown issue report")
    parser.add_argument(
        "--explain", action="store_true", help="Include a fix for each text warning"
    )
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.null and not args.stdin:
        parser.error("-z requires --stdin")
    compared = args.base is not None
    if compared and (args.demo or args.stdin or args.zip):
        parser.error("--base requires a Git tree or index, not --demo, --stdin or --zip")
    if compared and args.ref is None and not args.index:
        args.ref = "HEAD"
    if not (args.demo or args.stdin or args.zip) and not args.root.is_dir():
        parser.error("Expected an existing directory")
    options = (args.limit, args.target, args.prefix)
    try:
        if args.ref is not None or args.index:
            issues = inspect_paths(git_paths(args.root, args.ref), *options)
            if compared:
                try:
                    baseline = inspect_paths(git_paths(args.root, args.base), *options)
                except (subprocess.CalledProcessError, ValueError) as error:
                    raise ValueError(
                        "Cannot read --base revision. Check the name and fetch the base commit "
                        "if using a shallow clone."
                    ) from error
                issues = new_findings(issues, baseline)
        elif args.zip:
            issues = inspect_paths(zip_paths(args.zip), *options, archive=True)
        elif args.stdin:
            issues = inspect_paths(parse_paths(sys.stdin.buffer.read(), args.null), *options)
        elif args.demo:
            issues = inspect_paths(EXAMPLES, *options)
        else:
            issues = scan(args.root, *options)
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", "replace").strip()
        parser.error(f"Cannot read Git names. Check the repository and revision. {detail!r}")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(issues, indent=2))
    elif args.markdown:
        print(markdown(issues, compared=compared))
    else:
        for item in issues:
            print(describe(item))
            if args.explain:
                print("  " + HINTS[item["kind"]])
        print(len(issues), "new warning(s)" if compared else "warning(s)")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
