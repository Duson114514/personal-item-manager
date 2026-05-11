# 私人物品管理系统

个人物品全生命周期管理工具，支持录入、分类展示、折旧分析、日均成本曲线、心愿单、统计图表。

数据存储在本地文件，**无需安装任何数据库软件**，解压即用。

## 环境要求

- Python 3.10+

就这一个依赖。数据库用 SQLite（Python 自带），不需要 MySQL。

## 快速开始

```bash
# 1. 安装依赖（就一个 flask）
pip install -r requirements.txt

# 2. 初始化数据库（建表 + 示例分类）
python init_db.py

# 3. 启动服务
python app.py

# 4. 浏览器打开 http://localhost:8000
```

## 功能说明

| 页面 | 功能 |
|------|------|
| **首页** | 总资产概览、按分类展示物品、点击物品可查看日均成本变化曲线（含未来预测） |
| **仓库** | 物品表单录入、列表搜索筛选、编辑、单删、批量删除 |
| **心愿单** | 添加想买的物品、设置优先级和预估价格 |
| **统计** | 购入/卖出/总日均成本汇总、分类饼图、月度趋势、使用年限、折旧率散点、每日成本柱状图 |

## 数据备份与恢复

```bash
python backup.py              # 备份（生成 SQL 文件）
python backup.py --list       # 查看备份列表
python backup.py --restore backups/backup_xxx.sql  # 恢复
```

也可以直接复制 `data/personal_items.db` 文件作为备份。

## 配置

可选项集中在 `config.py`，一般不需要改：

```python
SERVER_PORT = 8000   # 网页端口
```

## 项目文件

```
├── app.py              # Flask 后端 API
├── init_db.py          # 建表 + 初始数据
├── backup.py           # 数据备份/恢复
├── config.py           # 配置
├── db.py               # 数据库抽象层
├── requirements.txt    # 依赖（仅 flask）
├── templates/
│   └── index.html      # 前端页面
├── data/               # 数据库文件（自动生成）
│   └── personal_items.db
├── uploads/            # 上传图片（自动生成）
└── backups/            # 备份文件（自动生成）
```
