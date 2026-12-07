import argparse
import os
import sys
import time

from . import diff
from .repo import Repo, RepoError


def build_parser():
    p = argparse.ArgumentParser(prog="minigit", description="A tiny Git-like version control system")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    a = sub.add_parser("add"); a.add_argument("paths", nargs="+")
    c = sub.add_parser("commit"); c.add_argument("-m", "--message", required=True)
    sub.add_parser("log")
    sub.add_parser("status")
    k = sub.add_parser("checkout"); k.add_argument("target")
    b = sub.add_parser("branch"); b.add_argument("name", nargs="?")
    d = sub.add_parser("diff"); d.add_argument("path")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "init":
            Repo.init(".")
            print("Initialized empty minigit repository")
            return 0
        repo = Repo(".")
        if args.cmd == "add":
            repo.add(args.paths)
        elif args.cmd == "commit":
            sha = repo.commit(args.message)
            print(f"[{repo.current_branch() or 'detached'} {sha[:7]}] {args.message}")
        elif args.cmd == "log":
            for sha, info in repo.log():
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(info["time"])))
                print(f"commit {sha}\nAuthor: {info['author']}\nDate:   {when}\n\n    {info['message']}\n")
        elif args.cmd == "status":
            st = repo.status()
            print(f"On branch {repo.current_branch() or '(detached)'}")
            for label, key in (("Staged", "staged"), ("Not staged", "unstaged")):
                for kind, path in st[key]:
                    print(f"  {label}: {kind}: {path}")
            for path in st["untracked"]:
                print(f"  Untracked: {path}")
            if not any(st.values()):
                print("nothing to commit, working tree clean")
        elif args.cmd == "checkout":
            repo.checkout(args.target)
            print(f"Switched to {args.target}")
        elif args.cmd == "branch":
            if args.name:
                repo.create_branch(args.name)
            else:
                for name in repo.branches():
                    print(("* " if name == repo.current_branch() else "  ") + name)
        elif args.cmd == "diff":
            head = repo.head_commit()
            old = ""
            if head and args.path in repo.commit_tree(head):
                old = repo.store.read(repo.commit_tree(head)[args.path])[1].decode()
            new = open(os.path.join(repo.work, args.path), encoding="utf-8").read()
            print(diff.format_diff(old, new, args.path) or "no changes", end="")
            print()
        return 0
    except (RepoError, KeyError) as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
