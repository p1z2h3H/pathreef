"""Find checkout hazards before sharing a directory across operating systems."""
import argparse
import json
import os
import re
import unicodedata

DEVICE = re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]) *(\.|$)', re.I)


def scan(root, limit=240):
    issues = []

    def report(kind, path, **details):
        issues.append(dict(kind=kind, path=path, **details))

    def failed(error):
        report("unreadable", os.path.relpath(error.filename, root))

    for folder, dirs, files in os.walk(root, onerror=failed):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        seen = {}
        for name in sorted(dirs + files):
            path = os.path.relpath(os.path.join(folder, name), root)
            key = unicodedata.normalize("NFC", name.rstrip(" .").casefold())
            if key in seen:
                report("collision", path, other=seen[key])
            seen.setdefault(key, path)
            if DEVICE.match(name):
                report("device", path)
            if re.search(r'[\x00-\x1f<>:"/\\|?*]', name):
                report("invalid-character", path)
            if name.endswith((" ", ".")):
                report("trailing-space-or-dot", path)
            if len(path.encode("utf-16-le", "surrogatepass")) // 2 > limit:
                report("long-path", path)
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--limit", type=int, default=240)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not os.path.isdir(args.root) or args.limit < 1:
        parser.error("choose an existing directory and a positive limit")
    issues = scan(args.root, args.limit)
    if args.json:
        print(json.dumps(issues, indent=2))
    else:
        for item in issues:
            print(item["kind"], repr(item["path"]),
                  "vs " + repr(item["other"]) if "other" in item else "")
        print(len(issues), "warning(s)")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
