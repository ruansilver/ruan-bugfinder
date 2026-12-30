"""检查真实副本和机械操作。Agent 的裁决另见 evals。"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = "ruan-bugfinder"
PACKAGE = ROOT / "src" / NAME
INSTALL = ROOT / "install/install.py"
PYTHON = [sys.executable, "-B", "-X", "utf8"]


class Sandbox(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.skills = self.root / "临时 skills"
        self.package = self.skills / NAME

    def invoke(self, *args, success=True):
        result = subprocess.run([*PYTHON, *args], cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result.stdout if success else result.stderr


class ProductTests(Sandbox):
    def test_installed_bundle_from_outside(self):
        self.invoke(INSTALL, "--skills-dir", self.skills)
        self.invoke(INSTALL, "--skills-dir", self.skills, "--check")
        entry = self.package / "SKILL.md"
        metadata = entry.read_text(encoding="utf-8").split("---\n")[1]
        self.assertIn(f"name: {NAME}\n", metadata)
        self.assertIn('  version: "1.1.0"\n', metadata)
        ui = (self.package / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertRegex(ui, r'default_prompt: ".*\$ruan-bugfinder\b')
        files = {"SKILL.md", "scripts/bugfinder.py",
                 "assets/issue.md", "assets/run.md", "assets/coverage.md",
                 "references/investigation.md", "references/verification.md",
                 "references/handoff.md", "references/continuity.md"}
        visited = set()
        pending = [entry]
        while pending:
            current = pending.pop()
            name = current.relative_to(self.package).as_posix()
            if name in visited:
                continue
            visited.add(name)
            self.assertTrue(current.is_file(), name)
            if current.suffix == ".md":
                for link in re.findall(r'\]\(([^)]+)\)', current.read_text(encoding="utf-8")):
                    self.assertFalse(Path(link).is_absolute(), link)
                    pending.append((current.parent / link).resolve())
        self.assertEqual(visited, files)
        expected = files | {"agents/openai.yaml"}
        self.assertEqual({p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob("*")
                          if p.is_file() and "__pycache__" not in p.parts}, expected)
        for path in expected:
            self.assertEqual((self.package / path).read_bytes(), (PACKAGE / path).read_bytes())
        self.invoke(self.package / "scripts/bugfinder.py", "--help")

    def test_missing_link_target_cannot_replace_working_copy(self):
        clone = self.root / "mirror"
        shutil.copytree(PACKAGE, clone / "src" / NAME)
        installer = clone / "install/install.py"
        installer.parent.mkdir()
        shutil.copyfile(INSTALL, installer)
        self.invoke(installer, "--skills-dir", self.skills)
        asset = Path("assets/issue.md")
        before = (self.package / asset).read_bytes()
        (clone / "src" / NAME / asset).unlink()
        self.invoke(installer, "--skills-dir", self.skills, success=False)
        self.assertEqual((self.package / asset).read_bytes(), before)
        self.invoke(INSTALL, "--skills-dir", self.skills, "--check")


class RecordsTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.script = PACKAGE / "scripts/bugfinder.py"
        self.docs = self.root / "AI bug docs"
        self.issues = self.docs / "issues"
        self.closed = self.issues / "closed"
        self.closed.mkdir(parents=True)
        (self.docs / "runs").mkdir()
        (self.docs / "runs/R010.md").touch()
        for file in (self.issues / "B001-甲.md", self.issues / "B002-乙.md",
                     self.issues / "B003-丙.md", self.closed / "B999-丁.md"):
            file.write_text(file.stem + " 原卡", encoding="utf-8")
        self.out = self.root / "一次交付"

    def bundle(self, *ids, success=False):
        return self.invoke(self.script, "bundle", self.docs, self.out, "--reviewed", *ids, success=success)

    def test_next_ids_include_archives_and_reject_conflicts(self):
        self.assertEqual(json.loads(self.invoke(self.script, "ids", self.docs)),
                         {"run": "R011", "issue": "B1000"})
        conflict = self.closed / "B0001-重复.md"
        conflict.touch()
        self.invoke(self.script, "ids", self.docs, success=False)
        self.bundle("B001")
        self.assertFalse(self.out.exists())
        conflict.unlink()
        (self.docs / "runs/来源不明.md").touch()
        self.invoke(self.script, "ids", self.docs, success=False)

    def test_copy_only_selected_and_never_replace(self):
        self.bundle("B003", "B001", success=True)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["B001-甲.md", "B003-丙.md"])
        card = self.issues / "B001-甲.md"
        original = card.read_bytes()
        card.write_bytes(b"changed")
        self.bundle("B001", "B002")
        self.assertEqual((self.out / card.name).read_bytes(), original)
        self.assertFalse((self.out / "B002-乙.md").exists())

    def test_reject_unreviewed_closed_missing_duplicate_or_linked(self):
        self.invoke(self.script, "bundle", self.docs, self.out, "B001", success=False)
        for bad in ("B999", "B777", "B001", "../B002"):
            self.bundle("B001", bad)
            self.assertFalse(self.out.exists())
        self.invoke(self.script, "bundle", self.docs, self.docs / "input",
                    "--reviewed", "B001", success=False)
        self.assertFalse((self.docs / "input").exists())
        (self.issues / "B004-引用.md").symlink_to(self.closed / "B999-丁.md")
        self.bundle("B004")
        self.assertFalse(self.out.exists())

    def test_card_identity_checked_before_creating_destination(self):
        card = self.issues / "B002-乙.md"
        for heading in ("# B001 错卡", "# 无编号\n正文 B002", "# B002 与 B003",
                        "# B002 第一张\n# B003 第二张", "B0022 混淆", "# B002x"):
            with self.subTest(heading=heading):
                card.write_text(heading, encoding="utf-8")
                error = self.bundle("B001", "B002")
                self.assertIn(card.name, error)
                self.assertFalse(self.out.exists())
        card.write_bytes("\ufeff\n# B002 乙\r\n~~~\n# B123 示例\n~~~\n关联 B009".encode())
        self.bundle("B001", "B002", success=True)
        self.assertEqual((self.out / card.name).read_bytes(), card.read_bytes())

    def test_missing_references_report_sources_and_resolve_after_archive(self):
        card = self.issues / "B001-甲.md"
        old = card.read_bytes()
        card.unlink()
        coverage = self.docs / "覆盖地图.md"
        run = self.docs / "runs/R010.md"
        coverage.write_text("| 对象 | 活跃编号 | 已关闭编号 |\n| --- | --- | --- |\n"
                            "| 归档 | B001 | B999 |\n", encoding="utf-8")
        run.write_text("# R010\n关联问题　B001、B002\n", encoding="utf-8")
        msg = self.invoke(self.script, "ids", self.docs, success=False)
        for value in (coverage.name, run.name, "B001"):
            self.assertIn(value, msg)
        (self.closed / card.name).write_bytes(old)
        self.assertEqual(json.loads(self.invoke(self.script, "ids", self.docs))["issue"], "B1000")
        run.write_text("关联批次：R004\n", encoding="utf-8")
        self.assertIn("R004", self.invoke(self.script, "ids", self.docs, success=False))

    def test_map_alone_can_prevent_reusing_first_lost_number(self):
        docs = self.root / "legacy"
        docs.mkdir()
        coverage = docs / "覆盖地图.md"
        coverage.write_text("| 入口 | 活跃问题 | 已关闭问题 |\n| --- | --- | --- |\n"
                            "| 选项 A\\|B | — | B001 |\n", encoding="utf-8")
        before = coverage.read_bytes()
        msg = self.invoke(self.script, "ids", docs, success=False)
        self.assertIn("B001", msg)
        self.assertEqual(list(docs.iterdir()), [coverage])
        self.assertEqual(coverage.read_bytes(), before)

    def test_reference_positions_only(self):
        run = self.docs / "runs/R010.md"
        run.write_text("# R010\n示例 B888、R501\n~~~md\n关联问题 B900\n~~~\n"
                       "| 结论 | 正式卡 |\n| --- | --- |\n| 对照 B881 | B0002 |\n",
                       encoding="utf-8")
        self.invoke(self.script, "ids", self.docs)
        (self.issues / "B002-乙.md").unlink()
        self.assertIn("B0002", self.invoke(self.script, "ids", self.docs, success=False))

    def test_new_library_and_known_placeholders(self):
        unrelated = self.root / "misc"
        unrelated.mkdir()
        (unrelated / "memo.md").touch()
        self.invoke(self.script, "ids", unrelated, success=False)
        fresh = self.root / "fresh"
        (fresh / "runs").mkdir(parents=True)
        (fresh / "runs/.gitkeep").touch()
        (fresh / "issues").mkdir()
        (fresh / "issues/.DS_Store").touch()
        self.assertEqual(json.loads(self.invoke(self.script, "ids", fresh)),
                         {"issue": "B001", "run": "R001"})
        (fresh / "issues/.other").touch()
        self.invoke(self.script, "ids", fresh, success=False)

    def test_numeric_identity_preserves_width_and_refuses_zero(self):
        (self.docs / "runs/R0010.md").touch()
        self.invoke(self.script, "ids", self.docs, success=False)
        (self.docs / "runs/R010.md").unlink()
        (self.issues / "B001-甲.md").rename(self.issues / "B0001-甲.md")
        self.assertEqual(json.loads(self.invoke(self.script, "ids", self.docs))["run"], "R0011")
        self.bundle("B001", "B0001")
        self.assertFalse(self.out.exists())
        self.bundle("B001", success=True)
        self.assertTrue((self.out / "B0001-甲.md").exists())
        (self.issues / "B000-空.md").touch()
        self.invoke(self.script, "ids", self.docs, success=False)

    def test_restricted_output_encoding_after_copy(self):
        card = self.issues / "B004-🌿.md"
        card.write_text("# B004 新问题", encoding="utf-8")
        result = subprocess.run([*PYTHON, self.script, "bundle", self.docs, self.out,
                                 "--reviewed", "B004"], cwd=self.root, capture_output=True,
                                env=dict(os.environ, PYTHONIOENCODING="gbk"))
        self.assertEqual((self.out / card.name).read_bytes(), card.read_bytes())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.decode("gbk")), [card.name])
