"""
数据库抽象层 — SQLite（无需安装任何数据库软件）
数据存储在 data/personal_items.db 文件中
"""
import sqlite3
import os
from config import DB_PATH


class DictCursor:
    """模拟 pymysql DictCursor，fetch 返回 dict"""
    def __init__(self, conn):
        self.conn = conn
        self.cur = conn.cursor()
        self.cur.row_factory = sqlite3.Row

    def execute(self, sql, params=None):
        if params is None:
            return self.cur.execute(sql)
        return self.cur.execute(sql, params)

    def executemany(self, sql, params):
        return self.cur.executemany(sql, params)

    def fetchone(self):
        row = self.cur.fetchone()
        return dict(row) if row else None

    def fetchall(self):
        return [dict(r) for r in self.cur.fetchall()]

    @property
    def lastrowid(self):
        return self.cur.lastrowid

    @property
    def rowcount(self):
        return self.cur.rowcount

    @property
    def description(self):
        return self.cur.description

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class DB:
    """数据库连接包装，接口兼容 pymysql.Connection"""
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")

    def cursor(self):
        return DictCursor(self.conn)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def get_db():
    """获取数据库连接（每次新建，用完 close）"""
    return DB()
