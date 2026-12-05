#!/usr/bin/env python3
"""Tests for the one-line Bitcoin + AI agents prediction entry.

Run from this directory:  python3 test_entry.py

Covers:
  * the winning line itself -- exact text, character count, byte count;
  * the gate, applied to the RAW BYTES the program writes, not to a
    re-typed string;
  * determinism -- two runs into two different directories are
    byte-identical;
  * destination precedence -- argv beats $MAKEFUN_OUTPUT_DIR beats the
    /output/entry.txt default;
  * rejection -- lines that break the gate are refused, never written;
  * hygiene -- the entry is standard-library only and writes no trailing
    newline (the judge's byte tie-break reads the file as-is).
"""

import ast
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")

sys.path.insert(0, HERE)
import main as entry  # noqa: E402

# The round-robin winner (see GATE-REPORT.md): 136 characters.
EXPECTED_LINE = (
    "Next week an AI agent will accidentally become Bitcoin's biggest "
    "holder after misreading 'buy the dip' as 'buy the entire dip, forever.'"
)
EXPECTED_CHARS = 136


class TestWinningLine(unittest.TestCase):
    def test_exact_text(self):
        self.assertEqual(entry.LINE, EXPECTED_LINE)

    def test_char_and_byte_counts(self):
        self.assertEqual(len(entry.LINE), EXPECTED_CHARS)
        self.assertEqual(len(entry.LINE.encode("utf-8")), EXPECTED_CHARS)

    def test_gate_passes(self):
        self.assertEqual(entry.validate(entry.LINE), [])

    def test_single_line(self):
        self.assertNotIn("\n", entry.LINE)
        self.assertNotIn("\r", entry.LINE)

    def test_single_sentence(self):
        # One sentence: exactly one sentence-ending period, at the end
        # (inside the closing quote of 'buy the entire dip, forever.').
        self.assertEqual(entry.LINE.count("."), 1)
        self.assertTrue(entry.LINE.endswith(".'"))

    def test_on_subject(self):
        # Judge criterion 1: predicts what Bitcoin AND AI agents do.
        self.assertIn("Bitcoin", entry.LINE)
        self.assertIn("AI agent", entry.LINE)
        self.assertIn("Next week", entry.LINE)

    def test_within_gate_limit(self):
        self.assertTrue(1 <= len(entry.LINE) <= 280)


class TestWriteAndBytes(unittest.TestCase):
    def run_main(self, args, env=None):
        merged = dict(os.environ)
        merged.pop("MAKEFUN_OUTPUT_DIR", None)
        if env:
            merged.update(env)
        return subprocess.run(
            [sys.executable, MAIN] + args,
            capture_output=True, text=True, env=merged, timeout=30,
        )

    def test_writes_exact_bytes_no_newline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            proc = self.run_main([path])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(path, "rb") as handle:
                raw = handle.read()
            self.assertEqual(raw, EXPECTED_LINE.encode("utf-8"))
            self.assertFalse(raw.endswith(b"\n"))

    def test_gate_applied_to_raw_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            self.assertEqual(self.run_main([path]).returncode, 0)
            with open(path, "rb") as handle:
                raw = handle.read()
            text = raw.decode("utf-8")
            self.assertTrue(1 <= len(text) <= 280)
            self.assertTrue(text.strip())

    def test_deterministic_two_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "a", "entry.txt")
            second = os.path.join(tmp, "b", "entry.txt")
            self.assertEqual(self.run_main([first]).returncode, 0)
            self.assertEqual(self.run_main([second]).returncode, 0)
            with open(first, "rb") as handle:
                one = handle.read()
            with open(second, "rb") as handle:
                two = handle.read()
            self.assertEqual(one, two)

    def test_env_dir_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run_main([], env={"MAKEFUN_OUTPUT_DIR": tmp})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(os.path.join(tmp, "entry.txt"), "rb") as handle:
                self.assertEqual(handle.read(), EXPECTED_LINE.encode("utf-8"))

    def test_argv_beats_env_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_path = os.path.join(tmp, "env", "entry.txt")
            argv_path = os.path.join(tmp, "argv", "entry.txt")
            proc = self.run_main(
                [argv_path], env={"MAKEFUN_OUTPUT_DIR": os.path.join(tmp, "env")}
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(os.path.exists(argv_path))
            self.assertFalse(os.path.exists(env_path))


class TestResolveOutput(unittest.TestCase):
    def test_default(self):
        old = os.environ.get("MAKEFUN_OUTPUT_DIR")
        try:
            if "MAKEFUN_OUTPUT_DIR" in os.environ:
                del os.environ["MAKEFUN_OUTPUT_DIR"]
            self.assertEqual(entry.resolve_output(["main.py"]), "/output/entry.txt")
        finally:
            if old is not None:
                os.environ["MAKEFUN_OUTPUT_DIR"] = old

    def test_env_dir(self):
        os.environ["MAKEFUN_OUTPUT_DIR"] = "/tmp/somewhere"
        try:
            self.assertEqual(
                entry.resolve_output(["main.py"]), "/tmp/somewhere/entry.txt"
            )
        finally:
            del os.environ["MAKEFUN_OUTPUT_DIR"]

    def test_argv_wins(self):
        os.environ["MAKEFUN_OUTPUT_DIR"] = "/tmp/somewhere"
        try:
            self.assertEqual(
                entry.resolve_output(["main.py", "/tmp/elsewhere/out.txt"]),
                "/tmp/elsewhere/out.txt",
            )
        finally:
            del os.environ["MAKEFUN_OUTPUT_DIR"]


class TestRejection(unittest.TestCase):
    def test_empty(self):
        self.assertTrue(entry.validate(""))

    def test_whitespace_only(self):
        self.assertTrue(entry.validate("   \t  "))

    def test_over_limit(self):
        self.assertTrue(entry.validate("x" * 281))
        self.assertEqual(entry.validate("x" * 280), [])

    def test_multi_line(self):
        self.assertTrue(entry.validate("first line\nsecond line"))

    def test_write_entry_refuses_bad_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "entry.txt")
            self.assertEqual(entry.write_entry(path, "x" * 281), 1)
            self.assertFalse(os.path.exists(path))


class TestHygiene(unittest.TestCase):
    def test_stdlib_only(self):
        tree = ast.parse(open(MAIN, encoding="utf-8").read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertTrue(imported <= {"os", "sys"}, imported)

    def test_no_network_or_random(self):
        tree = ast.parse(open(MAIN, encoding="utf-8").read())
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, ast.Import):
                names.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[0])
        for banned in ("socket", "urllib", "requests", "random", "subprocess"):
            self.assertNotIn(banned, names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
