import unittest

from minigit.diff import diff_lines, format_diff


class DiffTests(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(diff_lines(["a", "b"], ["a", "b"]), [(" ", "a"), (" ", "b")])

    def test_add_and_remove(self):
        self.assertEqual(
            diff_lines(["a", "b", "c"], ["a", "x", "c"]),
            [(" ", "a"), ("-", "b"), ("+", "x"), (" ", "c")],
        )

    def test_from_empty(self):
        self.assertEqual(diff_lines([], ["a"]), [("+", "a")])

    def test_format(self):
        out = format_diff("a\nb\n", "a\nc\n", "f.txt")
        self.assertIn("--- a/f.txt", out)
        self.assertIn("-b", out)
        self.assertIn("+c", out)
        self.assertEqual(format_diff("same\n", "same\n", "f"), "")


if __name__ == "__main__":
    unittest.main()
