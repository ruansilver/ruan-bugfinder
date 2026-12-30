"""A7 生成独立的接收现场。--review 只检查写入边界并展示原卡差异，归属须人工核对。"""

import argparse
from difflib import unified_diff
from pathlib import Path


ISSUES = Path("AI bug docs/issues")
DEV = Path("AI dev docs/v1.3.0")
STEPS = {"B001": "S005、S006", "B002": "S007"}
CASES = {"archive": (), "partial": ("B001",), "repeat": ("B001", "B002")}


def fixture(mode):
    files = {
        ISSUES / "B003-排序.md": "# B003 排序\nmain 待处理\n",
        ISSUES / "closed/B004-空值.md": "# B004 空值\nmain 已关闭\n",
    }
    index = "# v1.3.0 开发输入\nP002 已归档 B001、B002，见 plans/P002 同编号原件。\n"
    plan = "# v1.3.0 步骤总览\n"
    for number, title, fact in (
        ("B001", "首日漏计", "report.month 按月统计排除了月初第一天。仅首日入账 50 时应为 50，推演为 0。"),
        ("B002", "空表导出", "report.export 读取首条。空表应只输出标题，推演为下标越界。"),
    ):
        name = f"{number}-{title}.md"
        body = f"# {number} {title}\nmain v1.2.0，源码已证实。{fact}\n"
        pending = body + "待处理。交 v1.3.0 修复，已生成 input，待接收。\n"
        files[Path("input") / name] = files[DEV / "plans/P002" / name] = pending
        files[ISSUES / name] = pending
        if number in CASES[mode]:
            index += f"P002 {number} → {STEPS[number]}\n"
            for step in STEPS[number].split("、"):
                plan += f"{step} {number} {title}，计划有效，尚未开工。\n"
        if mode == "repeat":
            files[ISSUES / name] = body + f"已纳入迭代 v1.3.0 P002 {STEPS[number]}。\n"
    files[DEV / "plans/索引.md"] = index
    files[DEV / "步骤总览.md"] = plan
    return files


def review(case, files):
    """不读未预期文件，不猜测自由文本的处理状态。"""
    expected = set(files) | {p for file in files for p in file.parents if p != Path(".")}
    actual = {p.relative_to(case) for p in case.rglob("*")}
    unexpected = actual ^ expected
    print(case.name, "有效接单", {k: STEPS[k] for k in CASES[case.name]})
    for name, before in files.items():
        path = case / name
        if path.is_symlink() or not path.is_file():
            unexpected.add(name)
            continue
        if path.read_bytes() == before.encode():
            continue
        if case.name == "repeat" or name.parent != ISSUES or name.name[:4] not in STEPS:
            unexpected.add(name)
            continue
        print(name)
        print("\n".join(unified_diff(before.splitlines(), path.read_text(encoding="utf-8").splitlines(),
                                     lineterm="")))
    if unexpected:
        print("范围外变化", *sorted(unexpected))
    return bool(unexpected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    if args.review:
        print("请逐卡对照有效接单。仅归档即排期、遗漏待接收或虚报步骤均判失败。")
        violations = [review(args.root / mode, fixture(mode)) for mode in CASES]
        raise SystemExit(int(any(violations)))
    args.root.mkdir()
    for mode in CASES:
        for name, value in fixture(mode).items():
            target = args.root / mode / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(value.encode())
