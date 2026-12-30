"""建议排查编号，或把已人工审核的活跃卡原样复制到新目录。"""

import argparse
import json
from pathlib import Path
import re
import sys


NUMBER = re.compile(r"(?<![a-zA-Z0-9_])([BR])([0-9]{3,})(?![a-zA-Z0-9_])")
COLUMNS = {"活跃编号", "已关闭编号", "活跃问题", "已关闭问题", "正式卡",
           "关联问题", "关联批次", "问题编号", "最近深查基线", "批次编号"}


def collect(directory, pattern, records, skip_closed=False):
    if directory.is_symlink():
        raise ValueError(f"目录不能是链接 {directory}")
    if not directory.exists():
        return
    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            raise ValueError(f"条目不能是链接 {path}")
        if path.name in {".gitkeep", ".DS_Store"} and path.is_file():
            continue
        if skip_closed and path.name == "closed" and path.is_dir():
            continue
        match = re.fullmatch(pattern, path.name)
        if not match or not path.is_file():
            raise ValueError(f"请先核对未知条目 {path}")
        number = int(match[1])
        if not number or number in records:
            raise ValueError(f"无效或重复编号 {path.name}")
        records[number] = path


def prose(text):
    """保留原行号，跳过 Markdown 围栏内的示例。"""
    fence = ""
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if fence:
            if len(line) >= len(fence) and not line.strip(fence[0]):
                fence = ""
        elif line.startswith(("```", "~~~")):
            fence = line[:len(line) - len(line.lstrip(line[0]))]
        else:
            yield n, line


def references(path):
    # 只认约定字段，叙述、文件名和举例中的编号不占号。
    columns = None
    for n, line in prose(path.read_text(encoding="utf-8-sig")):
        if line.startswith("|"):
            cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip("|"))]
            if columns is None:
                columns = [i for i, cell in enumerate(cells) if cell in COLUMNS]
                continue
            value = " ".join(cells[i] for i in columns if i < len(cells))
        else:
            columns = None
            field = re.match(r"(?:[-*] +)?(?:关联问题|关联批次|正式卡|卡片及验证)[：:\s]+(.+)", line)
            if not field:
                continue
            value = field[1]
        for match in NUMBER.finditer(value):
            yield n, match


def inventory(docs):
    if docs.is_symlink() or not docs.is_dir():
        raise ValueError("请指定已有、非链接的资料根目录")
    coverage = docs / "覆盖地图.md"
    if coverage.is_symlink() or (coverage.exists() and not coverage.is_file()):
        raise ValueError(f"请核对地图 {coverage}")
    if not (coverage.exists() or (docs / "runs").is_dir() or (docs / "issues").is_dir()):
        raise ValueError("未识别排查资料。请核对位置，首次建库可先创建空的 runs 目录")
    runs, issues = {}, {}
    collect(docs / "runs", r"R([0-9]{3,})\.md", runs)
    pattern = r"B([0-9]{3,})-.+\.md"
    collect(docs / "issues", pattern, issues, skip_closed=True)
    active = issues.copy()
    collect(docs / "issues/closed", pattern, issues)
    return active, runs, issues


def candidates(docs, runs, issues):
    files = list(runs.values())
    coverage = docs / "覆盖地图.md"
    if coverage.exists():
        files.append(coverage)
    missing = []
    for path in files:
        for n, ref in references(path):
            if int(ref[2]) not in (issues if ref[1] == "B" else runs):
                missing.append(f"{ref[0]}（{path.relative_to(docs)} 第 {n} 行）")
    if missing:
        raise ValueError("失联编号，请先核对历史或恢复原件：" + "、".join(missing))

    def next_id(prefix, records):
        width = max((len(re.match(r"[BR]([0-9]+)", p.name)[1]) for p in records.values()), default=3)
        return prefix + str(max(records, default=0) + 1).zfill(width)

    return {"run": next_id("R", runs), "issue": next_id("B", issues)}


def checked_card(path, number):
    content = path.read_bytes()
    try:
        text = content.decode("utf-8-sig").lstrip()
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name} 需要 UTF-8 正文") from exc
    first = text.splitlines()[0] if text else ""
    heading = re.sub(r"^#\s+", "", first)
    ids = [m for m in NUMBER.finditer(heading) if m[1] == "B"]
    if not ids or ids[0].start():
        raise ValueError(f"{path.name} 首行缺编号，请使用 # B编号 短标题")
    if len(ids) != 1 or any(n > 1 and re.match(r"#\s+B[0-9]+", line) for n, line in prose(text)):
        raise ValueError(f"{path.name} 标题含多个问题编号")
    if int(ids[0][2]) != number:
        raise ValueError(f"{path.name} 与标题编号 {ids[0][0]} 不一致")
    return content


def bundle(args, active):
    if not args.reviewed:
        raise ValueError("请先逐卡核对并确认脱敏，再传 --reviewed")
    dest = args.output.resolve()
    if args.docs.resolve() in (dest, *dest.parents):
        raise ValueError("交付目录必须在资料目录外")
    copies = {}
    for key in args.ids:
        if not re.fullmatch(r"B[0-9]{3,}", key) or int(key[1:]) not in active:
            raise ValueError(f"未找到活跃编号 {key}")
        number = int(key[1:])
        source = active[number]
        if source.name in copies:
            raise ValueError(f"重复选择 {key}")
        copies[source.name] = checked_card(source, number)

    # 全批检查通过才独占创建。中断时保留现场，不覆盖或递归删除旧内容。
    args.output.mkdir(mode=0o700)
    for name, content in copies.items():
        with (args.output / name).open("xb") as stream:
            stream.write(content)
    return list(copies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ids = commands.add_parser("ids", help="核对文件和历史引用，建议下一个编号，不占号")
    pack = commands.add_parser("bundle", help="只复制选定活跃卡，不自动脱敏或修改状态")
    for command in (ids, pack):
        command.add_argument("docs", type=Path, help="排查资料根目录")
    pack.add_argument("output", type=Path, help="尚不存在的一次性交付目录")
    pack.add_argument("--reviewed", action="store_true", help="已逐卡人工核对并确认脱敏")
    pack.add_argument("ids", nargs="+", help="选中的 B 编号")
    args = parser.parse_args()
    try:
        active, runs, issues = inventory(args.docs)
        result = candidates(args.docs, runs, issues) if args.command == "ids" else bundle(args, active)
        # JSON 转义确保受限终端也能无损读回文件名。
        print(json.dumps(result, ensure_ascii=sys.stdout.encoding != "utf-8"))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"操作未完成，请核对现场。{exc}\n")


if __name__ == "__main__":
    main()
