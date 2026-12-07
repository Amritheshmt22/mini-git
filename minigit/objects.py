"""Content-addressed object database: blobs, trees and commits.

Every object is stored zlib-compressed under .minigit/objects/<2 hex>/<38 hex>,
named by the SHA-1 of "<type> <size>\\0<content>" (the same idea Git uses).
"""
import hashlib
import os
import zlib


class ObjectStore:
    def __init__(self, root):
        self.dir = os.path.join(root, "objects")

    def write(self, kind: str, data: bytes) -> str:
        header = f"{kind} {len(data)}".encode() + b"\0"
        sha = hashlib.sha1(header + data).hexdigest()
        path = os.path.join(self.dir, sha[:2], sha[2:])
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(zlib.compress(header + data))
        return sha

    def read(self, sha: str):
        path = os.path.join(self.dir, sha[:2], sha[2:])
        if not os.path.exists(path):
            raise KeyError(f"object {sha} not found")
        raw = zlib.decompress(open(path, "rb").read())
        header, _, data = raw.partition(b"\0")
        kind, size = header.decode().split()
        if int(size) != len(data):
            raise ValueError(f"object {sha} is corrupt")
        return kind, data

    def resolve_prefix(self, prefix: str) -> str:
        """Expand a short hash such as 'a1b2c3d' to the full one."""
        if len(prefix) < 4:
            raise KeyError("hash prefix too short (need 4+ characters)")
        folder = os.path.join(self.dir, prefix[:2])
        matches = []
        if os.path.isdir(folder):
            matches = [prefix[:2] + n for n in os.listdir(folder) if (prefix[:2] + n).startswith(prefix)]
        if not matches:
            raise KeyError(f"unknown revision {prefix}")
        if len(matches) > 1:
            raise KeyError(f"ambiguous revision {prefix}")
        return matches[0]


def encode_tree(entries) -> bytes:
    """entries: dict of path -> blob sha. One line per file, sorted: '<sha> <path>'."""
    return "".join(f"{sha} {path}\n" for path, sha in sorted(entries.items())).encode()


def decode_tree(data: bytes) -> dict:
    out = {}
    for line in data.decode().splitlines():
        sha, _, path = line.partition(" ")
        out[path] = sha
    return out


def encode_commit(tree, parent, message, author, timestamp) -> bytes:
    lines = [f"tree {tree}"]
    if parent:
        lines.append(f"parent {parent}")
    lines += [f"author {author}", f"time {timestamp}", "", message]
    return "\n".join(lines).encode()


def decode_commit(data: bytes) -> dict:
    head, _, message = data.decode().partition("\n\n")
    info = {"parent": None, "message": message}
    for line in head.splitlines():
        key, _, value = line.partition(" ")
        info[key] = value
    return info
