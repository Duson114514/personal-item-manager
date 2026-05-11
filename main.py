"""
私人物品管理系统 - 一键启动入口
"""
import os, sys, webbrowser, threading, time

# PyInstaller 打包后模板目录在 _MEIPASS 下
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(__file__)

# 数据目录在 exe 所在目录
if getattr(sys, 'frozen', False):
    DATA_DIR = os.path.dirname(sys.executable)
else:
    DATA_DIR = BASE_DIR

os.chdir(DATA_DIR)

# 设置 Flask 模板目录
import app as flask_app_mod
app = flask_app_mod.app
app.template_folder = os.path.join(BASE_DIR, "templates")
app.jinja_env.auto_reload = False

# 初始化数据库
import init_db
init_db.seed_data()

# 在后台线程中打开浏览器
def open_browser():
    time.sleep(2)
    webbrowser.open("http://localhost:8000")

threading.Thread(target=open_browser, daemon=True).start()

if __name__ == "__main__":
    flask_app_mod.main()
