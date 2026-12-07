"""The repository: init, add, commit, log, status, checkout, branches."""
import os
import time

from . import objects

DIR = ".minigit"
IGNORE = {DIR, ".git", "__pycache__"}


class RepoError(Exception):
    pass


class Repo:
    def __init__(self, path="."):
        self.work = os.path.abspath(path)
        self.git = os.path.join(self.work, DIR)
        self.store = objects.ObjectStore(self.git)

    # ---- setup ----
    @classmethod
    def init(cls, path="."):
        repo = cls(path)
        if os.path.exists(repo.git):
            raise RepoError("repository already exists")
        os.makedirs(os.path.join(repo.git, "objects"))
        os.makedirs(os.path.join(repo.git, "refs", "heads"))
        repo._write("HEAD", "ref: refs/heads/main\n")
        repo._write("index", "")
        return repo

    def _require(self):
        if not os.path.isdir(self.git):
            raise RepoError("not a minigit repository (run init first)")

    def _read(self, name):
        p = os.path.join(self.git, name)
        return open(p).read() if os.path.exists(p) else None

    def _write(self, name, text):
        p = os.path.join(self.git, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    # ---- index (staging area) ----
    def _index(self):
        text = self._read("index") or ""
        return objects.decode_tree(text.encode())

    def _save_index(self, entries):
        self._write("index", objects.encode_tree(entries).decode())

    def add(self, paths):
        self._require()
        index = self._index()
        for p in paths:
            full = os.path.join(self.work, p)
            files = []
            if os.path.isdir(full):
                for dirpath, dirs, names in os.walk(full):
                    dirs[:] = [d for d in dirs if d not in IGNORE]
                    files += [os.path.join(dirpath, n) for n in names]
            elif os.path.isfile(full):
                files.append(full)
            else:
                if p in index:
                    del index[p]  # file was deleted: stage the removal
                    continue
                raise RepoError(f"pathspec '{p}' did not match any files")
            for f in files:
                rel = os.path.relpath(f, self.work).replace(os.sep, "/")
                index[rel] = self.store.write("blob", open(f, "rb").read())
        self._save_index(index)

    # ---- refs ----
    def current_branch(self):
        head = (self._read("HEAD") or "").strip()
        return head[len("ref: refs/heads/"):] if head.startswith("ref: refs/heads/") else None

    def head_commit(self):
        branch = self.current_branch()
        if branch:
            ref = self._read(f"refs/heads/{branch}")
            return ref.strip() if ref else None
        return (self._read("HEAD") or "").strip() or None

    def branches(self):
        d = os.path.join(self.git, "refs", "heads")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def commit_tree(self, sha):
        _, data = self.store.read(sha)
        return objects.decode_tree(self.store.read(objects.decode_commit(data)["tree"])[1])

    # ---- commits ----
    def commit(self, message, author="minigit user <user@example.com>"):
        self._require()
        if not message.strip():
            raise RepoError("empty commit message")
        index = self._index()
        parent = self.head_commit()
        if parent and index == self.commit_tree(parent):
            raise RepoError("nothing to commit")
        if not index and not parent:
            raise RepoError("nothing to commit (stage files with add)")
        tree = self.store.write("tree", objects.encode_tree(index))
        sha = self.store.write("commit", objects.encode_commit(tree, parent, message, author, int(time.time())))
        branch = self.current_branch()
        if branch:
            self._write(f"refs/heads/{branch}", sha + "\n")
        else:
            self._write("HEAD", sha + "\n")
        return sha

    def log(self, start=None):
        self._require()
        sha, out = start or self.head_commit(), []
        while sha:
            _, data = self.store.read(sha)
            info = objects.decode_commit(data)
            out.append((sha, info))
            sha = info["parent"]
        return out

    # ---- status and checkout ----
    def _working_files(self):
        found = {}
        for dirpath, dirs, names in os.walk(self.work):
            dirs[:] = [d for d in dirs if d not in IGNORE]
            for n in names:
                f = os.path.join(dirpath, n)
                found[os.path.relpath(f, self.work).replace(os.sep, "/")] = f
        return found

    def status(self):
        self._require()
        index = self._index()
        head = self.commit_tree(self.head_commit()) if self.head_commit() else {}
        work = self._working_files()
        staged = sorted(
            [("new", p) for p in index if p not in head]
            + [("modified", p) for p in index if p in head and head[p] != index[p]]
            + [("deleted", p) for p in head if p not in index]
        )
        unstaged, untracked = [], []
        for p, full in sorted(work.items()):
            if p not in index:
                untracked.append(p)
            elif objects.hashlib.sha1(
                f"blob {os.path.getsize(full)}".encode() + b"\0" + open(full, "rb").read()
            ).hexdigest() != index[p]:
                unstaged.append(("modified", p))
        unstaged += [("deleted", p) for p in sorted(index) if p not in work]
        return {"staged": staged, "unstaged": unstaged, "untracked": untracked}

    def checkout(self, target):
        """Switch to a branch name or commit hash. Refuses if there are uncommitted changes."""
        self._require()
        st = self.status()
        if st["staged"] or st["unstaged"]:
            raise RepoError("you have uncommitted changes; commit them first")
        if target in self.branches():
            sha, head_text = self._read(f"refs/heads/{target}").strip(), f"ref: refs/heads/{target}\n"
        else:
            sha = self.store.resolve_prefix(target)
            head_text = sha + "\n"
        old = self.commit_tree(self.head_commit()) if self.head_commit() else {}
        new = self.commit_tree(sha)
        for p in old:
            if p not in new and os.path.exists(os.path.join(self.work, p)):
                os.remove(os.path.join(self.work, p))
        for p, blob in new.items():
            full = os.path.join(self.work, p)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as f:
                f.write(self.store.read(blob)[1])
        self._write("HEAD", head_text)
        self._save_index(new)

    def create_branch(self, name):
        self._require()
        if not name or "/" in name or name.startswith("."):
            raise RepoError("invalid branch name")
        if name in self.branches():
            raise RepoError(f"branch '{name}' already exists")
        head = self.head_commit()
        if not head:
            raise RepoError("make a commit before creating a branch")
        self._write(f"refs/heads/{name}", head + "\n")
