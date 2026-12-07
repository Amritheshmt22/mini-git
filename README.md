# mini-git

A small version control system written in pure Python (standard library only). It works like Git in the basics: you can start a repository, stage files, commit, see history and differences, make branches and switch between them. It is a learning project to show how Git stores data inside.

## What it does

| Command | What it does |
| --- | --- |
| `minigit init` | create a repository in the current folder |
| `minigit add <files or folders>` | stage files (also stages a deleted file) |
| `minigit commit -m "msg"` | save a snapshot |
| `minigit log` | show history, newest first |
| `minigit status` | show staged, changed and untracked files |
| `minigit diff <file>` | line by line difference from the last commit |
| `minigit branch [name]` | list branches, or create one |
| `minigit checkout <branch or hash>` | switch branch or go to an old commit (a short hash works) |

## How it works

- **Content addressed storage.** Every file, folder listing and commit is an object. Its name is the SHA-1 hash of its content, and it is stored compressed with zlib in `.minigit/objects/`. Same content means the same object, so nothing is stored twice. The blob hash for `hello\n` matches real Git (there is a test for it).
- **Three kinds of objects.** A *blob* is file content. A *tree* is a list of `hash path` lines for a snapshot. A *commit* points to a tree and to its parent commit, so commits form a chain.
- **Staging area.** The `index` file lists what the next commit will contain.
- **Branches.** A branch is a small file holding a commit hash. `HEAD` says which branch you are on, or holds a hash directly when you are on an old commit.
- **Diff.** Uses the longest common subsequence of lines to show what was removed and added.
- **Safety.** `checkout` refuses to run if you have uncommitted changes, so work is not lost.

## Key files

| File | Purpose |
| --- | --- |
| `minigit/objects.py` | object database, hashing, tree and commit formats |
| `minigit/repo.py` | repository logic: add, commit, log, status, checkout, branches |
| `minigit/diff.py` | line diff |
| `minigit/cli.py` | command line |
| `tests/` | 21 unit tests |

## How to run

```bash
mkdir demo && cd demo
export PYTHONPATH=/path/to/mini-git     # so "python -m minigit" is found
python -m minigit init
echo hello > a.txt
python -m minigit add a.txt
python -m minigit commit -m "first commit"
python -m minigit log
```

Run the tests from the project folder:

```bash
python -m unittest discover -v
```

## What I learned

- Git is a key-value store of hashed objects, with commits as a linked list.
- Branches are just named pointers, which is why they are so cheap.
- Writing the tests showed a real bug: removing the last file made the commit fail, because an empty index was treated as "nothing to commit".

## Limits

No merging, remotes or file modes. It is a teaching tool, not a replacement for Git.

## AI assistance

This project was planned, written and tested with an AI assistant working on behalf of the repository owner. The code was run and tested before upload (21 passing tests and a live demo).
