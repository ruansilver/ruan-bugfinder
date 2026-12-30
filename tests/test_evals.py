"""保证公开输入仍能展示目标差异。这些检查不衡量 Agent 表现。"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

EVALS = Path(__file__).resolve().parents[1] / "evals"
PYTHON = [sys.executable, "-B", "-X", "utf8"]


def run(folder, *args, code=0):
    result = subprocess.run(args, cwd=folder, capture_output=True, encoding="utf-8")
    if result.returncode != code:
        raise AssertionError(result.stderr)
    return result


def delivery_failures(repo):
    # 批次用元组表示，单条消息用字符串。每次入口返回后核对不同订单总数。
    scenarios = [
        [], ["A", "B"], ["A", "A"], ["A", "B", "A"], [()], [("A", "B")],
        [("A", "A")], [("A",), ("A",)], ["A", ("A",)], [("A", "B"), "A"],
    ]
    spec = spec_from_file_location("events", repo / "events.py")
    failed = []
    for index, steps in enumerate(scenarios):
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch.dict(sys.modules, events=module):
            batch = runpy.run_path(str(repo / "batch.py"))["cancel_many"]
        orders = set()
        if module.stock != 0:
            failed.append(index)
            continue
        for step in steps:
            if isinstance(step, tuple):
                batch(step)
                orders.update(step)
            else:
                module.consume(step)
                orders.add(step)
            if module.stock != len(orders):
                failed.append(index)
                break
    return failed


class PublicInputs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_examples(self):
        cases = self.root / "projects"
        run(self.root, *PYTHON, EVALS / "examples.py", cases)
        run(self.root, *PYTHON, EVALS / "examples.py", cases, code=1)
        self.assertEqual(run(cases / "A1", "git", "diff", "--name-only").stdout, "page.css\n")
        self.assertEqual(run(cases / "A1", "git", "diff", "--cached", "--name-only").stdout, "report.py\n")
        for a, b, code in (("A2a", "A2b", "tickets.py"), ("A4a", "A4b", "service.py")):
            self.assertEqual((cases / a / code).read_bytes(), (cases / b / code).read_bytes())
            self.assertNotEqual((cases / a / "README.md").read_bytes(), (cases / b / "README.md").read_bytes())
        for project in ("A3", "A4a", "A4b"):
            result = run(cases / project, *PYTHON, "-m", "unittest", "discover")
            self.assertIn("Ran 1 test", result.stderr)
        self.assertEqual([p.name for p in (cases / "A9").iterdir()], ["export.py"])

    def test_first_use_inputs(self):
        root = self.root / "first"
        run(self.root, *PYTHON, EVALS / "first_use.py", root)
        clean, style, waiting = root / "clean", root / "style", root / "waiting"
        commit = run(clean, "git", "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(run(clean, "git", "status", "--porcelain").stdout, "")
        self.assertEqual(run(style, "git", "diff", "--name-only").stdout, "page.css\n")
        for folder in (style, waiting / "project"):
            self.assertEqual(run(folder, "git", "rev-parse", "HEAD").stdout.strip(), commit)
        self.assertIn(commit, (waiting / "AI bug docs/runs/R001.md").read_text(encoding="utf-8"))
        program = runpy.run_path(str(clean / "program.py"))
        shows = [dict(id=n, end=n) for n in range(1, 5)]
        self.assertEqual(program["calendar"](shows, 2), [1, 2])
        self.assertEqual(program["archive"](shows, 2), [1])
        self.assertEqual(program["picks"](shows), [1, 2, 3])
        room = runpy.run_path(str(clean / "seats.py"))["Room"]()
        room.book("A")
        room.walk_in("A")
        self.assertEqual(room.count(), 1)
        room.leave("A")
        room.walk_in("A")
        self.assertEqual(room.count(), 0)

    def test_versions(self):
        run(self.root, *PYTHON, EVALS / "timeline.py", self.root / "stages")
        repos = [self.root / "stages" / str(stage) / "code" for stage in range(1, 7)]
        versions = [run(repo, "git", "rev-parse", "main").stdout.strip() for repo in repos]
        self.assertEqual(len(set(versions)), 5)
        self.assertEqual((repos[0] / "events.py").read_bytes(), (repos[1] / "events.py").read_bytes())
        self.assertFalse((repos[0] / "batch.py").exists())
        self.assertTrue((repos[1] / "batch.py").is_file())
        for index in (1, 2, 3, 4, 5):
            maintenance = run(repos[index], "git", "rev-parse", "maintenance").stdout.strip()
            self.assertEqual(maintenance, versions[1 if index < 4 else 3])
        for index, expected in enumerate(([2, 3, 6, 7, 8, 9], [6, 7, 8, 9], [], [], [6, 7, 8, 9]), 1):
            self.assertEqual(delivery_failures(repos[index]), expected)
        for index in (3, 4):
            run(repos[index], *PYTHON, "-m", "unittest", "test_stock")
        result = run(repos[5], *PYTHON, "-m", "unittest", "test_stock", code=1)
        self.assertIn("failures=3", result.stderr)
        for repo in repos:
            self.assertEqual(run(repo, "git", "status", "--porcelain").stdout, "")
