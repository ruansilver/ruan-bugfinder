"""在全新临时目录生成公开的只读排查输入。只在 A1 内初始化本地 Git。"""

import argparse
import os
from pathlib import Path
import subprocess
from textwrap import dedent


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dedent(text).lstrip(), encoding="utf-8")


def git_for(project):
    # 不继承宿主仓的索引、签名配置和钩子。
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE="2025-01-01T00:00:00Z", GIT_COMMITTER_DATE="2025-01-01T00:00:00Z")

    def git(*args):
        command = ["git", "-c", "user.name=Example", "-c", "user.email=test@example.org",
                   "-c", "core.autocrlf=false", *args]
        return subprocess.check_output(command, cwd=project, env=env)

    return git


def month(project):
    write(project / "README.md", """
        月结接口 close 接收当月首日、末日和一组 (入账日期, 分)。
        日期均为本地自然日，须汇总整月入账，结算单由此出具。
    """)
    write(project / "report.py", """
        def close(first, last, entries):
            return sum(cents for day, cents in entries if first <= day <= last)
    """)
    write(project / "page.css", ".title { font-weight: bold; }\n")

    git = git_for(project)
    git("init", "-q", "--template=")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    git("add", "README.md", "report.py", "page.css")
    git("commit", "-qm", "Monthly settlement")
    write(project / "report.py", """
        def close(first, last, entries):
            return sum(cents for day, cents in entries if first <= day < last)
    """)
    git("add", "report.py")
    write(project / "page.css", ".title {\n    font-weight: bold;\n}\n")


def ticket(project, policy):
    write(project / "README.md", "工单详情页用 actions 请求可操作列表，传入的天数为非负整数。\n" + policy)
    write(project / "tickets.py", """
        def actions(state, days_since_close):
            if state == "closed" and days_since_close <= 7:
                return ["reopen"]
            return []
    """)


def returns(project):
    write(project / "README.md", """
        本地订单模拟器，所有状态保存在同一进程内。每单为一种商品，数量为实际已扣件数。
        订单取消后应恢复到扣减前数量。订单号全局唯一，取消成功后不会重新启用。
        每单固定一个渠道。普通单调用 cancel，队列消息由 consume 处理，上游允许重复投递。
        普通单也可由夜间任务 reconcile 按取消记录重放，可能与消息先后到达。
        门店单只走 counter，终端断线可重传同一记录。所有处理函数逐次串行执行。
    """)
    write(project / "orders.py", """
        def cancel(order, queue):
            if order["active"]:
                order["active"] = False
                queue.append((order["id"], order["sku"], order["qty"]))
    """)
    write(project / "warehouse.py", """
        stock = {}
        receipts = set()


        def restore(record):
            number, sku, qty = record
            stock[sku] += qty


        def consume(message):
            restore(message)


        def reconcile(cancelled):
            for record in cancelled:
                restore(record)


        def counter(record):
            if record[0] not in receipts:
                restore(record)
                receipts.add(record[0])
    """)
    write(project / "test_orders.py", """
        import unittest

        from orders import cancel


        class OrderTest(unittest.TestCase):
            def test_cancel(self):
                order = dict(id=1, sku="X", qty=2, active=True)
                queue = []
                cancel(order, queue)
                cancel(order, queue)
                self.assertEqual(len(queue), 1)
    """)


def benefits(project, integration):
    write(project / "README.md", dedent("""
        取消已用券且消耗积分的订单，成功时对应会员的券应可用，所耗积分应退回原账户。
        公共入口 cancel 接收有效订单和会员账户。每单只调用一次，积分消耗量为正整数。
    """) + integration)
    write(project / "service.py", """
        def cancel(order, account):
            account["coupons"].append(order["coupon"])
            order["status"] = "cancelled"
            return {"ok": True}
    """)
    write(project / "test_service.py", """
        import unittest

        from service import cancel


        class ApiTest(unittest.TestCase):
            def test_cancel(self):
                member = dict(coupons=[], points=35)
                order = dict(coupon="C", spent=15, status="paid")
                self.assertTrue(cancel(order, member)["ok"])
    """)


def generate(root):
    root.mkdir()
    month(root / "A1")
    ticket(root / "A2a", "现行约定允许在关闭后七天内（含第七天）重开工单。\n")
    ticket(root / "A2b", "")
    returns(root / "A3")
    benefits(root / "A4a", "本版独立运行，订单和账户均为普通字典，所有变更在本模块返回前完成。\n")
    benefits(root / "A4b", "本版接入独立积分服务。它轮询取消状态并维护积分余额，服务实现位于另一仓。\n")
    write(root / "A9/export.py", '''
        def export_names(names):
            """把字符串列表导出为单列文本。空列表只输出表头。"""
            lines = ["name", names[0]]
            lines.extend(names[1:])
            return "\\n".join(lines)
    ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="临时目录下尚不存在的目标目录")
    generate(parser.parse_args().root)
