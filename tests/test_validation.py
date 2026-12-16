"""Tests for the input validators."""

import unittest

from inventory.exceptions import ValidationError
from inventory.validation import require_number, require_text


class TestRequireText(unittest.TestCase):
    def test_strips_whitespace(self):
        self.assertEqual(require_text("  pão ", "nome"), "pão")

    def test_rejects_empty_and_blank(self):
        for value in ("", "   ", None, 5):
            with self.assertRaises(ValidationError):
                require_text(value, "nome")


class TestRequireNumber(unittest.TestCase):
    def test_accepts_valid_numbers(self):
        self.assertEqual(require_number(0, "preço"), 0)
        self.assertEqual(require_number(2.5, "preço"), 2.5)

    def test_rejects_below_minimum(self):
        with self.assertRaises(ValidationError):
            require_number(-0.01, "preço")

    def test_allow_equal_false_rejects_the_minimum(self):
        with self.assertRaises(ValidationError):
            require_number(0, "quantidade", 0, allow_equal=False)

    def test_rejects_non_numbers_booleans_and_non_finite(self):
        for value in ("3", None, True, float("nan"), float("inf")):
            with self.assertRaises(ValidationError):
                require_number(value, "preço")


if __name__ == "__main__":
    unittest.main()
