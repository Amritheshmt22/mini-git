import os
import shutil
import tempfile
import unittest

from minigit.repo import Repo


class RepoTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.repo = Repo.init(self.dir)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, name):
        return open(os.path.join(self.dir, name)).read()

    def commit_file(self, name, text, msg):
        self.write(name, text)
        self.repo.add([name])
        return self.repo.commit(msg)
