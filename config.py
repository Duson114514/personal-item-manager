"""
系统配置
"""
import os, sys

# 数据库文件路径（SQLite，无需安装 MySQL）
if getattr(sys, 'frozen', False):
    # PyInstaller 打包后，数据目录在 exe 所在目录
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "data", "personal_items.db")

# 服务器配置
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8000            # 网页访问端口

# 备份目录
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
