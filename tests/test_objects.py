import shutil
import tempfile
import unittest

from minigit import objects


class ObjectTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = objects.ObjectStore(self.dir)

    def test_roundtrip(self):
        sha = self.store.write("blob", b"hello")
        self.assertEqual(self.store.read(sha), ("blob", b"hello"))

    def test_same_content_same_hash(self):
        self.assertEqual(self.store.write("blob", b"x"), self.store.write("blob", b"x"))

    def test_known_git_hash(self):
        # Git hashes the blob "hello\n" as ce013625030ba8dba906f756967f9e9ca394464a
        self.assertEqual(self.store.write("blob", b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_missing_object(self):
        with self.assertRaises(KeyError):
            self.store.read("0" * 40)

    def test_prefix(self):
        sha = self.store.write("blob", b"abc")
        self.assertEqual(self.store.resolve_prefix(sha[:6]), sha)
        with self.assertRaises(KeyError):
            self.store.resolve_prefix("ab")

    def test_tree_and_commit_codecs(self):
        entries = {"b.txt": "2" * 40, "a/x.txt": "1" * 40}
        self.assertEqual(objects.decode_tree(objects.encode_tree(entries)), entries)
        data = objects.encode_commit("t" * 40, "p" * 40, "msg\nline2", "me", 5)
        info = objects.decode_commit(data)
        self.assertEqual((info["tree"], info["parent"], info["message"]), ("t" * 40, "p" * 40, "msg\nline2"))
        self.assertIsNone(objects.decode_commit(objects.encode_commit("t", None, "m", "me", 1))["parent"])


if __name__ == "__main__":
    unittest.main()
