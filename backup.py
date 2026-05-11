"""
数据库备份/恢复脚本 (SQLite)
备份: python backup.py             → 生成 backups/backup_YYYYMMDD_HHMMSS.sql
恢复: python backup.py --restore backups/backup_xxx.sql
"""
import sys
import os
import shutil
from datetime import datetime
from config import DB_PATH, BACKUP_DIR


def backup_sql():
    """SQL 文本导出（可读，跨版本兼容）"""
    import sqlite3
    os.makedirs(BACKUP_DIR, exist_ok=True)
    filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
    filepath = os.path.join(BACKUP_DIR, filename)

    conn = sqlite3.connect(DB_PATH)
    lines = [
        "-- 私人物品管理系统 - 数据备份 (SQLite)",
        f"-- 备份时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "-- 恢复方法: python backup.py --restore backups/backup_xxx.sql",
        "",
        "PRAGMA foreign_keys = OFF;",
        "",
    ]
    for line in conn.iterdump():
        lines.append(line)

    conn.close()
    lines.append("PRAGMA foreign_keys = ON;")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    size_kb = os.path.getsize(filepath) / 1024
    print(f"备份完成: {filepath} ({size_kb:.1f} KB)")


def backup_copy():
    """直接复制数据库文件（最快，但数据恢复时可能不兼容不同 SQLite 版本）"""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    filename = f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    filepath = os.path.join(BACKUP_DIR, filename)
    shutil.copy2(DB_PATH, filepath)
    size_kb = os.path.getsize(filepath) / 1024
    print(f"备份完成: {filepath} ({size_kb:.1f} KB)")


backup = backup_sql  # 默认使用 SQL 导出


def restore(filepath):
    """从 SQL 备份文件恢复"""
    if not os.path.exists(filepath):
        print(f"错误: 文件不存在: {filepath}")
        sys.exit(1)

    print(f"即将恢复: {filepath}")
    ans = input("这会覆盖当前数据库中的所有数据，确定？(y/n): ")
    if ans.lower() != "y":
        print("已取消")
        return

    import sqlite3

    # 先备份当前数据（安全第一）
    if os.path.exists(DB_PATH):
        safety = os.path.join(BACKUP_DIR, f"before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        shutil.copy2(DB_PATH, safety)
        print(f"已保留当前数据到: {safety}")

    # 读取备份 SQL
    with open(filepath, "r", encoding="utf-8") as f:
        sql = f.read()

    # 删除旧数据库，执行恢复
    os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(sql)
    conn.commit()
    conn.close()
    print("恢复完成！")


def list_backups():
    """列出所有备份文件"""
    if not os.path.exists(BACKUP_DIR):
        print("暂无备份文件")
        return
    files = sorted(
        [f for f in os.listdir(BACKUP_DIR) if f.endswith((".sql", ".db"))],
        reverse=True
    )
    if not files:
        print("暂无备份文件")
        return
    print(f"备份文件 ({len(files)} 个):")
    for f in files:
        path = os.path.join(BACKUP_DIR, f)
        size = os.path.getsize(path)
        mtime = datetime.fromtimestamp(os.path.getmtime(path))
        print(f"  {f}  ({size/1024:.1f} KB, {mtime.strftime('%Y-%m-%d %H:%M')})")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--restore":
        restore(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "--list":
        list_backups()
    else:
        backup()
