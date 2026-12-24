#!/usr/bin/env python3
"""Behavior tests for the planted-mistake runner."""

import json
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("plant_mistakes.py")
SOURCE = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
TEST = f'{sys.executable} -c "import code_under_test as c; assert c.add(1, 2) == 3"'
ADD = {"name": "add", "file": "code_under_test.py", "old": "a + b", "new": "a * b"}
SUB = {"name": "sub", "file": "code_under_test.py", "old": "a - b", "new": "b - a"}


class PlantMistakesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name, "repo")
        self.repo.mkdir()
        self.source = self.repo / "code_under_test.py"
        self.source.write_text(SOURCE, encoding="utf-8")

    def tearDown(self) -> None:
        self.assertEqual(self.source.read_text(encoding="utf-8"), SOURCE)
        self.tmp.cleanup()

    def command(self, mistakes: object, test: str, *extra: str) -> list[str]:
        path = Path(self.tmp.name, "mistakes.json")
        path.write_text(json.dumps(mistakes), encoding="utf-8")
        arguments = [str(path), "--repo", str(self.repo), "--test", test, *extra]
        return [sys.executable, "-B", str(SCRIPT), *arguments]

    def run_script(
        self,
        mistakes: object,
        test: str = TEST,
        *extra: str,
    ):
        return subprocess.run(
            self.command(mistakes, test, *extra),
            capture_output=True,
            check=False,
            text=True,
        )

    def test_reports_caught_and_survived(self) -> None:
        result = self.run_script([ADD, SUB])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("caught  add", result.stdout)
        self.assertIn("AssertionError", result.stdout)
        self.assertIn("SURVIVED  sub", result.stdout)
        self.assertIn("1/2 caught", result.stdout)
        # Python must not run a cached mistake after the code is back.
        after = subprocess.run(TEST, shell=True, cwd=self.repo, check=False)
        self.assertEqual(after.returncode, 0)
        self.assertEqual(self.run_script([ADD]).returncode, 0)

    def test_refuses_tests_that_fail_without_a_mistake(self) -> None:
        result = self.run_script([ADD], "echo broken; exit 1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("fails without a mistake", result.stderr)
        self.assertIn("broken", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_refuses_a_mistake_that_it_cannot_plant(self) -> None:
        cases = [
            ([], "at least one"),
            ([{"name": "x"}], "expected text in"),
            ([{**ADD, "old": "return"}], "occurs 2 times"),
            ([{**ADD, "old": "nowhere"}], "occurs 0 times"),
            ([{**ADD, "new": ADD["old"]}], "are the same"),
            ([{**ADD, "file": "../mistakes.json"}], "no such file"),
        ]
        for mistakes, message in cases:
            with self.subTest(message=message):
                result = self.run_script(mistakes)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_a_timeout_is_not_caught(self) -> None:
        test = "grep -q 'a + b' code_under_test.py || sleep 30"
        result = self.run_script([ADD], test, "--timeout", "1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("TIMEOUT  add", result.stdout)

    def test_puts_the_code_back_when_it_is_stopped(self) -> None:
        test = "grep -q 'a + b' code_under_test.py || { touch planted; sleep 30; }"
        process = subprocess.Popen(self.command([ADD], test))
        deadline = time.monotonic() + 20
        while not (self.repo / "planted").exists():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=10), 143)


if __name__ == "__main__":
    unittest.main()
