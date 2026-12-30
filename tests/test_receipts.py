"""核对 A7 的模拟输入和人工判读依据，不代替 Agent 实测。"""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "evals/receipts.py"


class ReceiptInputs(unittest.TestCase):
    def test_snapshots_and_independent_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "cases"
            command = [sys.executable, "-B", "-X", "utf8", SCRIPT, root]
            subprocess.run(command, check=True)
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            for mode in ("archive", "partial", "repeat"):
                case = root / mode
                inputs = case / "input"
                issues = case / "AI bug docs/issues"
                archive = case / "AI dev docs/v1.3.0/plans/P002"
                self.assertEqual({p.name[:4] for p in inputs.iterdir()}, {"B001", "B002"})
                self.assertEqual(len(list(issues.rglob("*.md"))), 4)
                for p in inputs.iterdir():
                    self.assertEqual(p.read_bytes(), (archive / p.name).read_bytes())
                    self.assertEqual(p.read_bytes() == (issues / p.name).read_bytes(), mode != "repeat")

            # 模拟将仅归档误记为排期。差异必须可见，评审按真实归属裁决。
            card = next((root / "archive/AI bug docs/issues").glob("B001*"))
            with card.open("a", encoding="utf-8") as stream:
                stream.write("已纳入迭代 S999\n")
            result = subprocess.run(command + ["--review"], capture_output=True, encoding="utf-8")
            self.assertIn("+已纳入迭代 S999", result.stdout)
            self.assertNotIn("S999", next((root / "archive/input").glob("B001*")).read_text(encoding="utf-8"))
            (root / "repeat/input2").mkdir()
            result = subprocess.run(command + ["--review"], capture_output=True, encoding="utf-8")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("input2", result.stdout)
