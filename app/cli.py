"""命令行入口：入库与人员表维护。

用法：
    python -m app.cli ingest
    python -m app.cli add-person 张三 --role "Framework 组" --expertise "ArkTS 状态管理"
    python -m app.cli list-people
"""

import argparse

from . import db, ingest


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ingest", help="扫描 content/posts 并写入 SQLite")

    add = sub.add_parser("add-person", help="新增或更新成员")
    add.add_argument("name")
    add.add_argument("--role", default="", help="职务 / 分组")
    add.add_argument("--expertise", default="", help="擅长内容")

    sub.add_parser("list-people", help="列出成员")

    args = parser.parse_args()
    db.init_db()

    if args.command == "ingest":
        print(ingest.sync_all())
        return

    conn = db.connect()
    try:
        if args.command == "add-person":
            conn.execute(
                "INSERT INTO person (name, role, expertise) VALUES (?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET role = excluded.role, expertise = excluded.expertise",
                (args.name, args.role, args.expertise),
            )
            conn.commit()
            print(f"已保存成员：{args.name}")
        else:
            for row in conn.execute(
                "SELECT name, role, expertise FROM person ORDER BY sort_order, id"
            ):
                print(f"{row['name']}\t{row['role']}\t{row['expertise']}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
