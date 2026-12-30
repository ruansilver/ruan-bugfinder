"""只在临时目录模拟源码仓和宿主，绝不指向实际安装。"""

from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


NAME = "ruan-bugfinder"
INSTALL = Path(__file__).resolve().parents[1] / "install" / "install.py"


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def snapshot(root):
    return {p.relative_to(root): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


class InstallTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.installer = self.root / "开发仓/install/install.py"
        self.installer.parent.mkdir(parents=True)
        shutil.copyfile(INSTALL, self.installer)
        self.source = self.root / "开发仓/src" / NAME
        self.skills = self.root / "本地 skills"
        self.target = self.skills / NAME

    def fixture(self):
        for name in runpy.run_path(str(INSTALL))["REQUIRED"]:
            put(self.source / name, "模拟运行文件")
        put(self.source / "SKILL.md", f"---\nname: {NAME}\ndescription: fixture\n---\n示例")
        put(self.source / "references/流程.md", "第一版")

    def invoke(self, *args, error=None, parent=None):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", self.installer,
             "--skills-dir", parent or self.skills, *args],
            cwd=self.root, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)

    def test_no_source_or_missing_entry_does_not_create_destination(self):
        self.invoke(error="SKILL.md")
        put(self.source / ".gitkeep", "")
        self.invoke("--check", error="SKILL.md")
        self.invoke(error="SKILL.md")
        self.assertFalse(self.skills.exists())

    def test_empty_or_truncated_entry_cannot_replace_previous_install(self):
        self.fixture()
        self.invoke()
        before = snapshot(self.skills)
        for broken in ("  ", "---\nname: ruan-bugfinder\n", "---\nname: wrong\n---\nBody"):
            with self.subTest(entry=broken):
                put(self.source / "SKILL.md", broken)
                self.invoke(error="SKILL.md")
                self.assertEqual(snapshot(self.skills), before)

    def test_check_install_update_and_repeat(self):
        self.fixture()
        put(self.source / "scripts/__pycache__/tool.pyc", "忽略")
        put(self.source / ".gitkeep", "")
        self.invoke("--check", error="未安装")
        self.assertFalse(self.skills.exists())
        other = self.skills / "other/SKILL.md"
        put(other, "保留")
        self.invoke()
        self.assertFalse((self.target / ".gitkeep").exists())
        self.assertFalse((self.target / "scripts/__pycache__").exists())
        self.assertEqual((self.target / "references/流程.md").read_text(encoding="utf-8"), "第一版")
        before = snapshot(self.skills)
        self.invoke()
        self.invoke("--check")
        self.assertEqual(before, snapshot(self.skills))
        (self.source / "references/流程.md").unlink()
        put(self.source / "references/新规则.md", "第二版")
        self.invoke("--check", error="需更新")
        self.assertEqual(before, snapshot(self.skills))
        self.invoke()
        self.invoke("--check")
        self.assertFalse((self.target / "references/流程.md").exists())
        self.assertEqual((self.target / "references/新规则.md").read_text(encoding="utf-8"), "第二版")
        self.assertEqual(other.read_text(encoding="utf-8"), "保留")

    def test_preserves_unmanaged_target_local_edits_and_extras(self):
        self.fixture()
        put(self.target / "SKILL.md", "本地已有")
        before = snapshot(self.skills)
        self.invoke(error="安装记录")
        self.assertEqual(before, snapshot(self.skills))
        (self.target / "SKILL.md").unlink()
        self.invoke()
        put(self.source / "references/新增.md", "新文件")
        for name in ("自留文件", "SKILL.md"):
            p = self.target / name
            put(p, "不要改动")
            before = snapshot(self.skills)
            self.invoke(error=name)
            self.invoke("--check", error=name)
            self.assertEqual(before, snapshot(self.skills))
            p.unlink()

    def test_rejects_overlap_and_links(self):
        self.fixture()
        self.invoke(parent=self.source.parent, error="重叠")
        self.skills.mkdir()
        try:
            self.target.symlink_to(self.root, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        self.invoke(error="链接")
        self.target.unlink()
        (self.source / "references/链接").symlink_to(self.installer)
        self.invoke(error="链接")
        self.assertFalse(self.target.exists())

    def test_failed_switch_restores_old_or_reports_backup_location(self):
        self.fixture()
        self.invoke()
        before = snapshot(self.target)
        put(self.source / "references/新增.md", "新文件")
        sync = runpy.run_path(str(self.installer))["sync"]
        rename = Path.rename

        def failing_rename(path, destination):
            if path.name in blocked:
                raise OSError("不可移动")
            return rename(path, destination)

        with patch.object(Path, "rename", failing_rename):
            blocked = {"new"}
            with self.assertRaisesRegex(OSError, "不可移动"):
                sync(self.skills, False)
            self.assertEqual(snapshot(self.target), before)
            blocked.add("old")
            with self.assertRaisesRegex(RuntimeError, "旧副本保留") as failed:
                sync(self.skills, False)
            old, = self.skills.glob(f".{NAME}-*/old")
            self.assertIn(str(old), str(failed.exception))
            self.assertEqual(snapshot(old), before)
