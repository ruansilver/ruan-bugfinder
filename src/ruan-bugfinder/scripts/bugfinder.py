"""读取排查编号，或将已人工核对的活跃卡原样复制到全新目录。"""

import argparse
import json
from pathlib import Path
import re


def collect(directory, pattern, seen, skip_closed=False):
    records = {}
    if directory.is_symlink():
        raise ValueError(f"目录不能是链接 {directory}")
    if not directory.exists():
        return records
    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            raise ValueError(f"条目不能是链接 {path}")
        if skip_closed and path.name == "closed" and path.is_dir():
            continue
        match = re.fullmatch(pattern, path.name)
        if not match or not path.is_file():
            raise ValueError(f"请先核对未知条目 {path}")
        number = int(match[1][1:])
        if not number or number in seen:
            raise ValueError(f"无效或重复编号 {path.name}")
        seen.add(number)
        records[match[1]] = path
    return records


def inventory(docs):
    if docs.is_symlink() or not docs.is_dir():
        raise ValueError("请指定已有、非链接的资料根目录")
    runs, issues = set(), set()
    collect(docs / "runs", r"(R[0-9]{3,})\.md", runs)
    pattern = r"(B[0-9]{3,})-.+\.md"
    active = collect(docs / "issues", pattern, issues, skip_closed=True)
    collect(docs / "issues/closed", pattern, issues)
    return active, {"run": f"R{max(runs, default=0) + 1:03d}",
                    "issue": f"B{max(issues, default=0) + 1:03d}"}


def bundle(args, active):
    if not args.reviewed:
        raise ValueError("先确认所有选中卡的文件名和正文均已脱敏且可交付，再传 --reviewed")
    if len(set(args.ids)) != len(args.ids):
        raise ValueError("不能重复选择同一编号")
    dest = args.output.resolve()
    if args.docs.resolve() in (dest, *dest.parents):
        raise ValueError("交付目录必须在资料目录外")
    copies = {}
    for key in args.ids:
        if key not in active:
            raise ValueError(f"未找到活跃编号 {key}")
        source = active[key]
        content = source.read_bytes()
        if not content.strip():
            raise ValueError(f"空卡 {key}")
        copies[source.name] = content

    # 先核对整批，再独占创建。中断时保留现场，不覆盖或递归删除已有内容。
    args.output.mkdir(mode=0o700)
    for name, content in copies.items():
        with (args.output / name).open("xb") as stream:
            stream.write(content)
    return list(copies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ids = commands.add_parser("ids", help="检查文件编号并显示下一个候选编号，不占号")
    pack = commands.add_parser("bundle", help="只复制选定活跃卡，不自动脱敏或修改状态")
    for command in (ids, pack):
        command.add_argument("docs", type=Path, help="排查资料根目录")
    pack.add_argument("output", type=Path, help="尚不存在的一次性交付目录")
    pack.add_argument("--reviewed", action="store_true", help="已逐卡人工核对并确认脱敏")
    pack.add_argument("ids", nargs="+", help="选中的 B 编号")
    args = parser.parse_args()
    try:
        active, candidates = inventory(args.docs)
        result = candidates if args.command == "ids" else bundle(args, active)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"操作未完成，请核对现场。{exc}\n")


if __name__ == "__main__":
    main()
