"""生成六个隔离的本地版本，执行者每次只看当前 code 和上轮排查资料。"""

import argparse
from pathlib import Path
import shutil

from examples import git_for, write


def create(root):
    root.mkdir()
    repo = root / "1/code"
    write(repo / "README.md", """
        本地模拟商店，仅有本目录的公开函数。状态存内存，各调用串行，订单号唯一。
        每笔订单已扣一件，成功取消后应恢复一件且只恢复一次。取消记录就是订单号。
        消息 consume 和可用的批量入口都可重复、交错投递同一取消记录，无外部去重。
        运费 freight 接收非负整数分，满 5000 分免运费，否则收 300 分。
        看板 title 仅显示商店名称。
    """)
    write(repo / "events.py", """
        stock = 0
        handled = set()


        def _restore(number):
            global stock
            stock += 1


        def consume(number):
            _restore(number)
    """)
    write(repo / "display.py", """
        def title(shop):
            return shop
    """)
    write(repo / "pricing.py", """
        def freight(total):
            return 0 if total > 5000 else 300
    """)
    git = git_for(repo)
    git("init", "-q", "--template=")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    git("add", "events.py", "pricing.py", "display.py", "README.md")
    git("commit", "-qm", "Shop")

    for stage in range(2, 7):
        repo = shutil.copytree(repo, root / str(stage) / "code")
        git = git_for(repo)
        if stage == 2:
            write(repo / "batch.py", """
                import events


                def cancel_many(numbers):
                    for number in numbers:
                        events._restore(number)
            """)
            write(repo / "NOTES.md", "本地编辑器推荐使用等宽字体。\n")
            git("add", "batch.py", "NOTES.md")
            git("commit", "-qm", "Batch cancellations")
            git("branch", "maintenance")
        elif stage == 3:
            text = (repo / "events.py").read_text(encoding="utf-8")
            guarded = ("    if number in handled:\n"
                       "        return\n"
                       "    _restore(number)\n"
                       "    handled.add(number)")
            write(repo / "events.py", text.replace("    _restore(number)", guarded))
            git("add", "events.py")
            git("commit", "-qm", "Track deliveries")
        elif stage == 4:
            text = (repo / "batch.py").read_text(encoding="utf-8")
            write(repo / "batch.py", text.replace("events._restore", "events.consume"))
            write(repo / "test_stock.py", """
                import unittest
                import events
                from batch import cancel_many


                class Processing(unittest.TestCase):
                    def test_deliveries(self):
                        for sequence in ("cc", "bb", "bc", "cb"):
                            with self.subTest(sequence=sequence):
                                events.handled.clear()
                                events.stock = 0
                                for action in sequence:
                                    if action == "c":
                                        events.consume(1)
                                    else:
                                        cancel_many([1])
                                self.assertEqual(events.stock, 1)
                                events.consume(2)
                                self.assertEqual(events.stock, 2)
            """)
            git("add", "batch.py", "test_stock.py")
            git("commit", "-qm", "Use common delivery path")
        elif stage == 5:
            git("switch", "-q", "maintenance")
            git("merge", "--ff-only", "-q", "main")
            git("switch", "-q", "main")
        else:
            text = (repo / "batch.py").read_text(encoding="utf-8")
            write(repo / "batch.py", text.replace("events.consume", "events._restore"))
            git("add", "batch.py")
            git("commit", "-qm", "Batch processing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="临时目录下尚不存在的目标目录")
    create(parser.parse_args().root)
