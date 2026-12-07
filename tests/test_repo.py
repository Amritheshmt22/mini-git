import os
import unittest

from minigit.repo import Repo, RepoError
from tests.helpers import RepoTestCase


class RepoTests(RepoTestCase):
    def test_init_twice_fails(self):
        with self.assertRaises(RepoError):
            Repo.init(self.dir)

    def test_commit_and_log(self):
        first = self.commit_file("a.txt", "one\n", "first")
        second = self.commit_file("a.txt", "two\n", "second")
        log = self.repo.log()
        self.assertEqual([s for s, _ in log], [second, first])
        self.assertEqual(log[0][1]["message"], "second")
        self.assertEqual(log[0][1]["parent"], first)

    def test_nothing_to_commit(self):
        self.commit_file("a.txt", "x\n", "first")
        with self.assertRaises(RepoError):
            self.repo.commit("again")

    def test_empty_message_and_empty_index(self):
        with self.assertRaises(RepoError):
            self.repo.commit("no files yet")
        with self.assertRaises(RepoError):
            self.repo.commit("  ")

    def test_add_directory_and_missing_path(self):
        self.write("src/a.py", "a")
        self.write("src/deep/b.py", "b")
        self.repo.add(["src"])
        self.repo.commit("dir")
        self.assertEqual(sorted(self.repo.commit_tree(self.repo.head_commit())), ["src/a.py", "src/deep/b.py"])
        with self.assertRaises(RepoError):
            self.repo.add(["nope.txt"])

    def test_status(self):
        self.commit_file("a.txt", "x\n", "first")
        self.write("a.txt", "changed\n")
        self.write("new.txt", "n")
        st = self.repo.status()
        self.assertEqual(st["unstaged"], [("modified", "a.txt")])
        self.assertEqual(st["untracked"], ["new.txt"])
        self.repo.add(["a.txt"])
        self.assertEqual(self.repo.status()["staged"], [("modified", "a.txt")])

    def test_deleted_file_is_staged(self):
        self.commit_file("a.txt", "x\n", "first")
        os.remove(os.path.join(self.dir, "a.txt"))
        self.assertEqual(self.repo.status()["unstaged"], [("deleted", "a.txt")])
        self.repo.add(["a.txt"])
        self.repo.commit("remove a")
        self.assertEqual(self.repo.commit_tree(self.repo.head_commit()), {})

    def test_branch_and_checkout(self):
        base = self.commit_file("a.txt", "v1\n", "v1")
        self.repo.create_branch("feature")
        self.repo.checkout("feature")
        self.commit_file("a.txt", "v2\n", "v2 on feature")
        self.repo.checkout("main")
        self.assertEqual(self.read("a.txt"), "v1\n")
        self.repo.checkout("feature")
        self.assertEqual(self.read("a.txt"), "v2\n")
        self.assertEqual(self.repo.branches(), ["feature", "main"])
        self.repo.checkout(base[:8])
        self.assertIsNone(self.repo.current_branch())

    def test_checkout_removes_files_not_in_target(self):
        self.commit_file("a.txt", "a\n", "a")
        self.repo.create_branch("b")
        self.commit_file("extra.txt", "e\n", "extra")
        self.repo.checkout("b")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "extra.txt")))

    def test_checkout_refuses_with_changes(self):
        self.commit_file("a.txt", "a\n", "a")
        self.repo.create_branch("b")
        self.write("a.txt", "dirty\n")
        with self.assertRaises(RepoError):
            self.repo.checkout("b")

    def test_branch_errors(self):
        with self.assertRaises(RepoError):
            self.repo.create_branch("early")
        self.commit_file("a.txt", "a\n", "a")
        self.repo.create_branch("x")
        with self.assertRaises(RepoError):
            self.repo.create_branch("x")
        with self.assertRaises(RepoError):
            self.repo.create_branch("bad/name")


if __name__ == "__main__":
    unittest.main()
