import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.repro import replay, validate


class ReproTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "check.py"
        self.cart = json.loads(Path("examples/cart/case.json").read_text())

    def cli(self, name, version, *options, code=0):
        folder = Path("examples") / name
        result = subprocess.run([sys.executable, "scripts/repro.py", folder/version,
                                 folder/"case.json", *options], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def verify(self, name, args):
        report = self.cli(name, "buggy", "--run-trusted", "--minimize", "--export", self.out)
        self.assertEqual(report["status"], "reproduced")
        self.assertEqual(report["args"], args)
        self.assertEqual(len(report["final"]), 3)
        for version, code in [("buggy",1), ("fixed",0)]:
            check = subprocess.run([sys.executable, self.out, Path("examples")/name/version],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, code, check.stderr)
            if code:
                self.assertIn("Regression:", check.stderr)
        self.assertEqual(self.cli(name, "fixed", "--run-trusted", code=1)["status"], "not_reproduced")

    def test_boundary(self):
        self.verify("cart", ["--subtotal","50"])

    def test_exception(self):
        self.verify("average", [])

    def test_required_option(self):
        self.verify("search", ["--ignore-case","--query","BLUE"])

    def test_preview(self):
        self.assertEqual(self.cli("cart", "buggy")["status"], "preview")

    def test_bad_control(self):
        self.cart["control"]["expected"]["stdout"] = "wrong"
        self.assertEqual(replay(Path("examples/cart/buggy"), self.cart, 2, False)["status"], "control_failed")

    def test_wrong_exception(self):
        case = json.loads(Path("examples/average/case.json").read_text())
        case["observed"]["stderr_suffix"] = "KeyError"
        self.assertEqual(replay(Path("examples/average/buggy"), case, 2, False)["status"], "different_failure")

    def test_inconsistent(self):
        outputs = [dict(exit=0, stdout=s+"\n", stderr="") for s in ["51","51","55","50"]]
        with patch("scripts.repro.execute", side_effect=outputs):
            self.assertEqual(replay(None, self.cart, 2, False)["status"], "inconsistent")

    def test_missing_signature(self):
        self.cart["observed"] = {"exit":1,"stdout":""}
        with self.assertRaisesRegex(ValueError,"stderr_suffix"):
            validate(Path("examples/cart/buggy").resolve(), self.cart)

    def test_escape(self):
        self.cart["entry"] = "../fixed/app.py"
        with self.assertRaisesRegex(ValueError,"relative"):
            validate(Path("examples/cart/buggy").resolve(), self.cart)
