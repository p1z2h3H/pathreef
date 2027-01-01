"""Reproduce three checkouts in temporary repositories. Python 3.10+ and Git 2.28+."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


SCANNER = Path(__file__).resolve().parents[1] / "pathreef.py"


def git(directory, *args, data="", check=True):
    result = subprocess.run(
        ["git", *args], cwd=directory, input=data, text=True, capture_output=True
    )
    if check and result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result


def make_tree(repo, rows):
    # mktree lets the fixture represent names the host cannot create on disk.
    # NUL delimiters avoid inserting CR into names on Windows text streams.
    lines = [f"{mode} {kind} {oid}\t{name}\0" for mode, kind, oid, name in rows]
    return git(repo, "mktree", "-z", data="".join(lines)).stdout.strip()


def make_source(root, report_dir, plan_name):
    git(root, "init", "-q", "--bare", "--initial-branch=main", "source.git")
    repo = root / "source.git"
    folders = {}
    for folder, file in (("Data", "raw.csv"), (report_dir, "report.csv"), ("docs", plan_name)):
        blob = git(repo, "hash-object", "-w", "--stdin", data=file + "\n").stdout.strip()
        folders.setdefault(folder, []).append(("100644", "blob", blob, file))
    dirs = [("040000", "tree", make_tree(repo, rows), key) for key, rows in folders.items()]
    tree = make_tree(repo, dirs)
    commit = git(
        repo, "-c", "user.name=Example", "-c", "user.email=example@example.invalid",
        "commit-tree", tree, "-m", "Three synthetic files",
    ).stdout.strip()
    git(repo, "update-ref", "refs/heads/main", commit)


def warnings(repo, *args):
    result = subprocess.run(
        [sys.executable, str(SCANNER), ".", "--target", "windows", "--json", *args],
        cwd=repo, capture_output=True, text=True,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip())
    return [item["kind"] for item in json.loads(result.stdout)]


def example(root, report_dir, plan_name):
    make_source(root, report_dir, plan_name)
    clone = git(root, "clone", "--quiet", "--no-local", "source.git", "copy", check=False)
    repo = root / "copy"
    print(f"\n{report_dir}/report.csv and docs/{plan_name} | clone exit {clone.returncode}")
    if clone.stderr:
        print(clone.stderr.strip())
    names = git(repo, "ls-tree", "-r", "--name-only", "HEAD").stdout.splitlines()
    if sorted(names) != sorted(["Data/raw.csv", f"{report_dir}/report.csv", f"docs/{plan_name}"]):
        raise RuntimeError(f"Unexpected fixture paths: {names}")
    files = sorted(
        f.relative_to(repo).as_posix()
        for folder in repo.iterdir()
        if folder.name != ".git" and folder.is_dir()
        for f in folder.iterdir()
        if f.is_file()
    )
    print("HEAD  ", names)
    print("Disk  ", files)
    print("Windows checks on HEAD", warnings(repo, "--ref", "HEAD"))
    print("Windows checks on disk", warnings(repo))


def main():
    # Do not inherit a hook's repository or index location in this child process.
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                "GIT_QUARANTINE_PATH", "GIT_PREFIX", "GIT_NAMESPACE"):
        os.environ.pop(key, None)
    with tempfile.TemporaryDirectory(prefix="pathreef-demo-") as tmp:
        print(git(tmp, "--version").stdout.strip())
        for n, pair in enumerate([("data", "plan?.md"), ("data", "plan.md"), ("Data", "plan.md")]):
            work = Path(tmp) / str(n)
            work.mkdir()
            example(work, *pair)


if __name__ == "__main__":
    main()
