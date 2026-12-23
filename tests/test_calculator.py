"""Tests unitaires pour le moteur arithmétique sécurisé de calculator.py."""

import unittest

from calculator import CalculatorError, format_result, safe_evaluate


class TestCalculator(unittest.TestCase):
    def test_basic_arithmetic_and_precedence(self) -> None:
        self.assertEqual(safe_evaluate("2 + 3 * 4"), 14)
        self.assertEqual(safe_evaluate("(2 + 3) * 4"), 20)
        self.assertEqual(safe_evaluate("-5 + 12"), 7)
        self.assertEqual(safe_evaluate("+8"), 8)
        self.assertEqual(safe_evaluate("10 // 3"), 3)
        self.assertEqual(safe_evaluate("10 % 3"), 1)
        self.assertEqual(safe_evaluate("2 ** 5"), 32)
        self.assertEqual(safe_evaluate("6 ÷ 2 × 3"), 9.0)
        self.assertEqual(safe_evaluate("10 − 2,5"), 7.5)

    def test_format_result(self) -> None:
        self.assertEqual(format_result(6.0), "6")
        self.assertEqual(format_result(7.5), "7.5")
        self.assertEqual(format_result(0.1 + 0.2), "0.3")
        self.assertEqual(format_result(42), "42")

    def test_division_by_zero_and_limits(self) -> None:
        with self.assertRaises(CalculatorError):
            safe_evaluate("10 / 0")
        with self.assertRaises(CalculatorError):
            safe_evaluate("10 // 0")
        with self.assertRaises(CalculatorError):
            safe_evaluate("10 % 0")
        with self.assertRaises(CalculatorError):
            safe_evaluate("9 ** 99999")
        with self.assertRaises(CalculatorError):
            safe_evaluate("")
        with self.assertRaises(CalculatorError):
            safe_evaluate("1" * 120)

    def test_security_blocks_code_injection(self) -> None:
        malicious_inputs = [
            "__import__('os').system('echo hack')",
            "open('secret.txt').read()",
            "eval('1+1')",
            "True + 1",
            "x + 2",
            "[1, 2, 3]",
            "{'a': 1}",
            "1 + (lambda: 2)()",
        ]
        for payload in malicious_inputs:
            with self.subTest(payload=payload):
                with self.assertRaises(CalculatorError):
                    safe_evaluate(payload)


if __name__ == "__main__":
    unittest.main()
