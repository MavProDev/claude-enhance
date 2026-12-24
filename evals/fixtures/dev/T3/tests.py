"""Unit tests for T3. Each input's expected.test_class names the class to run.

The grader writes the model's code to solution.py next to this file and runs
python3 -s -m unittest tests.<test_class> from that
directory. Plain unittest, no third-party imports.
"""
import importlib
import unittest

MODULE = "solution"


def fn(name):
    return getattr(importlib.import_module(MODULE), name)


class Test1IsPalindrome(unittest.TestCase):
    def test_cases(self):
        f = fn("is_palindrome")
        self.assertTrue(f("racecar"))
        self.assertTrue(f("A man, a plan, a canal: Panama"))
        self.assertTrue(f(""))
        self.assertTrue(f("No 'x' in Nixon"))
        self.assertFalse(f("hello"))
        self.assertFalse(f("ab"))
        self.assertTrue(f("1a1"))
        self.assertFalse(f("12"))  # digits are neither spaces nor punctuation


class Test2Chunk(unittest.TestCase):
    def test_cases(self):
        f = fn("chunk")
        self.assertEqual(f([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])
        self.assertEqual(f([1, 2, 3], 3), [[1, 2, 3]])
        self.assertEqual(f([], 4), [])
        self.assertEqual(f([1, 2], 5), [[1, 2]])
        with self.assertRaises(ValueError):
            f([1, 2], 0)
        with self.assertRaises(ValueError):
            f([1, 2], -1)


class Test3RomanToInt(unittest.TestCase):
    def test_cases(self):
        f = fn("roman_to_int")
        for s, n in [("I", 1), ("IV", 4), ("IX", 9), ("XLII", 42), ("XC", 90),
                     ("CDXLIV", 444), ("MCMXCIV", 1994), ("MMMCMXCIX", 3999)]:
            self.assertEqual(f(s), n, s)


class Test4ParseDuration(unittest.TestCase):
    def test_valid(self):
        f = fn("parse_duration")
        for s, n in [("1h30m", 5400), ("45s", 45), ("2h5s", 7205), ("1h 30m", 5400),
                     ("10m", 600), ("1h0m5s", 3605), ("0s", 0)]:
            self.assertEqual(f(s), n, s)

    def test_invalid(self):
        f = fn("parse_duration")
        for s in ["", "5x", "30m1h", "1h1h", "h", "1.5h"]:
            with self.assertRaises(ValueError, msg=s):
                f(s)


class Test5Slugify(unittest.TestCase):
    def test_cases(self):
        f = fn("slugify")
        self.assertEqual(f("Hello, World!"), "hello-world")
        self.assertEqual(f("  Café au lait  "), "cafe-au-lait")
        self.assertEqual(f("Crème Brûlée -- Recipe #2"), "creme-brulee-recipe-2")
        self.assertEqual(f("---"), "")
        self.assertEqual(f("Über_cool"), "uber-cool")
        self.assertEqual(f("2026 Q1 report"), "2026-q1-report")


class Test6Median(unittest.TestCase):
    def test_cases(self):
        f = fn("median")
        self.assertEqual(f([3, 1, 2]), 2)
        self.assertEqual(f([4, 1, 3, 2]), 2.5)
        self.assertEqual(f([7]), 7)
        self.assertEqual(f([-5, 10]), 2.5)
        with self.assertRaises(ValueError):
            f([])


class Test7Flatten(unittest.TestCase):
    def test_cases(self):
        f = fn("flatten")
        self.assertEqual(f([1, [2, [3, [4]]], 5]), [1, 2, 3, 4, 5])
        self.assertEqual(f([(1, 2), [3, (4, [5])]]), [1, 2, 3, 4, 5])
        self.assertEqual(f(["ab", ["cd", [b"ef"]]]), ["ab", "cd", b"ef"])
        self.assertEqual(f([]), [])
        self.assertEqual(f([[], [[]], 0]), [0])


class Test8CountWords(unittest.TestCase):
    def test_cases(self):
        f = fn("count_words")
        self.assertEqual(f("The cat and the hat."), {"the": 2, "cat": 1, "and": 1, "hat": 1})
        self.assertEqual(f("Don't stop, don't!"), {"don't": 2, "stop": 1})
        self.assertEqual(f("Route 66 -- route 66"), {"route": 2, "66": 2})
        self.assertEqual(f(""), {})
        self.assertEqual(f("'quoted' words"), {"quoted": 1, "words": 1})


if __name__ == "__main__":
    unittest.main()
