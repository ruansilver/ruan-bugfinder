"""在新目录生成可独立交给执行者的小项目，不写入技能或评分依据。"""

import argparse
from pathlib import Path
from shutil import copytree

from examples import git_for, write


def prepare(root):
    root.mkdir()
    repo = root / "clean"
    write(repo / "README.md", """
        本地放映日程。每个场次的编号唯一，时间用整数分钟。
        归档 archive 和日历 calendar 都展示结束时间不晚于当前分钟的场次。
        推荐 picks 接收按编辑顺序排列的场次。
        预订入口 book 和现场入口 walk_in 共享同一名单。一个人最多占一个座位。
        退出 leave 后应能再次加入，人数通过 count 查询。调用依次执行。
    """)
    write(repo / "program.py", """
        def archive(shows, now):
            return [s["id"] for s in shows if s["end"] < now]


        def calendar(shows, now):
            return [s["id"] for s in shows if s["end"] <= now]


        def picks(shows):
            return [s["id"] for s in shows[:3]]
    """)
    write(repo / "seats.py", """
        class Room:
            def __init__(self):
                self.names = set()
                self.total = 0

            def book(self, name):
                if name not in self.names:
                    self.names.add(name)
                    self.total += 1

            def walk_in(self, name):
                self.book(name)

            def leave(self, name):
                if name in self.names:
                    self.total -= 1

            def count(self):
                return self.total
    """)
    write(repo / "page.css", ".title { color: navy; }\n")
    git = git_for(repo)
    git("init", "-q", "--template=")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    git("add", "program.py", "seats.py", "README.md", "page.css")
    git("commit", "-qm", "Schedule")
    dirty = copytree(repo, root / "style")
    write(dirty / "page.css", ".title { color: teal; }\n")

    old = root / "waiting"
    copytree(repo, old / "project")
    commit = git("rev-parse", "HEAD").decode("ascii").strip()
    docs = old / "AI bug docs"
    write(docs / "覆盖地图.md", """
        # 放映日程覆盖地图
        仓 project，路径 ../project，main。约定范围只含推荐展示。
        | 分支与要核实的问题 | 关联入口 → 结果及源码位置 | 最近深查基线 | 排查情况及未完处 | 活跃编号 | 已关闭编号 |
        | --- | --- | --- | --- | --- | --- |
        | main · 推荐数量 | program.py:9–10 picks | R001 project | 已走完，数量口径待定 | — | — |
    """)
    write(docs / "runs/R001.md", f"""
        # R001 推荐展示 · 部分完成
        首次固定检查 project（../project）main {commit}，工作树干净。范围仅公开接口 picks 的展示数量。
        上轮已从调用和返回两侧核实 program.py:9–10，唯一入口，与其他模块无关联。传入按编辑顺序的 A、B、C、D，截断后只返回 A、B、C；三项按顺序全返回。源码推演，未运行，无测试。
        反证与覆盖复核已完成，无其他过滤、分页、数据源、补回或外部服务。README.md:3 只约定顺序。无未回报、未查或本地可做检查。
        唯一待验证：本版选了四个场次应该展几个？下一步等当前有效的展示上限或全量约定到达，再核对上述输入。没有卡。
    """)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    prepare(parser.parse_args().root)
