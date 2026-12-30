#!/usr/bin/env python3
"""从 src/ruan-bugfinder 安装、更新或只读核对指定目录中的副本。"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile


NAME = "ruan-bugfinder"
SOURCE = Path(__file__).resolve().parents[1] / "src" / NAME
RECEIPT = f".{NAME}-install.json"
REQUIRED = (
    "SKILL.md", "agents/openai.yaml", "scripts/bugfinder.py",
    "references/investigation.md", "references/verification.md",
    "references/continuity.md", "references/handoff.md",
    "assets/coverage.md", "assets/run.md", "assets/issue.md",
)


def inventory(root, *, source=False):
    files = {}

    def visit(directory):
        for path in sorted(directory.iterdir()):
            rel = path.relative_to(root)
            if path.is_symlink():
                raise ValueError(f"拒绝链接 {path}")
            if source and path.name == "__pycache__" and path.is_dir():
                continue
            if path.is_dir():
                if not source and not any(path.iterdir()):
                    raise ValueError(f"安装副本含未管理的空目录 {path}")
                visit(path)
                continue
            if not path.is_file():
                raise ValueError(f"拒绝特殊文件 {path}")
            name = rel.as_posix()
            if source:
                if name in {".gitkeep", ".gitignore"}:
                    continue
                if (name not in {"SKILL.md", "agents/openai.yaml"}
                        and not name.startswith(("references/", "scripts/", "templates/", "assets/"))):
                    raise ValueError(f"请核对包内的非运行文件 {path}")
            files[name] = hashlib.sha256(path.read_bytes()).hexdigest()

    visit(root)
    return files


def installed(target):
    found = inventory(target)
    if not found:
        return {}
    if not found.pop(RECEIPT, None):
        raise ValueError(f"缺少安装记录，请先核对并移出备份 {target}")
    previous = json.loads((target / RECEIPT).read_text(encoding="utf-8"))
    if not isinstance(previous, dict) or "SKILL.md" not in previous:
        raise ValueError(f"安装记录无效 {target / RECEIPT}")
    if found != previous:
        changes = sorted(k for k in found.keys() | previous.keys() if found.get(k) != previous.get(k))
        raise ValueError(f"副本有本地修改，已保留 {target}，请核对 {', '.join(changes)}")
    return found


def verify_source(expected):
    for name in REQUIRED:
        if name not in expected or not (SOURCE / name).read_bytes().strip():
            raise ValueError(f"运行包缺少必要文件或文件为空 {name}")
    # 仅检查本包约定的入口格式。完整 YAML 校验由开发时的 quick_validate 负责。
    text = (SOURCE / "SKILL.md").read_text(encoding="utf-8")
    header, marker, body = text.partition("\n---\n")
    lines = header.splitlines()
    if (not marker or not body.strip() or not lines or lines[0] != "---"
            or f"name: {NAME}" not in lines
            or not any(line.startswith("description: ") and line.partition(":")[2].strip() for line in lines)):
        raise ValueError("SKILL.md 入口不完整或名称不符")


def sync(parent, check):
    target = parent / NAME
    for folder in (SOURCE.parent, SOURCE, parent, target):
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f"拒绝链接或冲突目录 {folder}")
    dest = target.resolve()
    if dest == SOURCE or SOURCE in dest.parents or dest in SOURCE.parents:
        raise ValueError(f"安装目录与源码重叠 {target}")
    expected = inventory(SOURCE, source=True) if SOURCE.exists() else {}
    verify_source(expected)

    before = installed(target) if target.exists() else {}
    if before == expected:
        return f"已核验，内容一致 {target}"
    if check:
        raise ValueError(f"{'需更新' if before else '未安装'} {target}")

    parent.mkdir(parents=True, exist_ok=True)
    # 回滚也可能失败。此时保留工作目录，不能让临时目录管理器删除旧副本。
    work = Path(tempfile.mkdtemp(dir=parent, prefix=f".{NAME}-"))
    staged, old = work / "new", work / "old"
    try:
        for name in expected:
            dst = staged / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(SOURCE / name, dst)
        record = json.dumps(expected, ensure_ascii=False, sort_keys=True, indent=2)
        (staged / RECEIPT).write_text(record + "\n", encoding="utf-8")
        if installed(staged) != expected:
            raise ValueError("暂存副本校验失败")
        if target.is_symlink() or (installed(target) if target.exists() else {}) != before:
            raise ValueError(f"安装期间副本有变，请重新核对 {target}")
        if target.exists():
            target.rename(old)
        staged.rename(target)
    except BaseException:
        if old.exists():
            try:
                if target.exists() or target.is_symlink():
                    raise FileExistsError(target)
                old.rename(target)
            except OSError as exc:
                raise RuntimeError(f"未恢复安装目录，旧副本保留在 {old}") from exc
        shutil.rmtree(work)
        raise
    shutil.rmtree(work)
    return f"{'已更新' if before else '已安装'} {target}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-dir", required=True, type=Path, help="宿主扫描的 Skills 父目录")
    parser.add_argument("--check", action="store_true", help="只读核对安装副本")
    args = parser.parse_args()
    try:
        print(sync(args.skills_dir.expanduser(), args.check))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"安装检查失败，{exc}\n")


if __name__ == "__main__":
    main()
