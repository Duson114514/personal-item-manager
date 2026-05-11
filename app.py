"""
私人物品管理系统 - Flask 后端 (SQLite)
运行: python app.py
访问: http://localhost:8000
"""
import os, sys, json, uuid
from datetime import date, datetime

from flask import Flask, render_template, request, jsonify, send_from_directory, send_file
from db import get_db
from config import SERVER_HOST, SERVER_PORT

# PyInstaller 打包后模板目录在 sys._MEIPASS 下
if getattr(sys, 'frozen', False):
    template_dir = os.path.join(sys._MEIPASS, 'templates')
    app = Flask(__name__, template_folder=template_dir)
else:
    app = Flask(__name__)
app.jinja_env.auto_reload = True
app.config["TEMPLATES_AUTO_RELOAD"] = True
from config import BASE_DIR as APP_BASE_DIR
UPLOAD_DIR = os.path.join(APP_BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ==================== 页面 ====================

@app.route("/")
def index():
    return render_template("index.html")


# ==================== 分类 ====================

@app.route("/api/categories")
def get_categories():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT id, name, parent_id FROM categories ORDER BY sort_order")
        rows = cur.fetchall()
    db.close()
    # 先全部放入 children_map，再链接父子关系（防止 sort_order 导致子比父先出现）
    children_map = {r["id"]: {**r, "children": []} for r in rows}
    tree = []
    for r in children_map.values():
        if r["parent_id"] is None:
            tree.append(r)
        else:
            parent = children_map.get(r["parent_id"])
            if parent:
                parent["children"].append(r)
    return jsonify(tree)


# ==================== 位置 ====================

@app.route("/api/locations")
def get_locations():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT id, name, parent_id FROM locations ORDER BY sort_order")
        rows = cur.fetchall()
    db.close()
    children_map = {r["id"]: {**r, "children": []} for r in rows}
    tree = []
    for r in children_map.values():
        if r["parent_id"] is None:
            tree.append(r)
        else:
            parent = children_map.get(r["parent_id"])
            if parent:
                parent["children"].append(r)
    return jsonify(tree)


# ==================== 标签 ====================

@app.route("/api/tags")
def get_tags():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT id, name FROM tags ORDER BY id")
        rows = cur.fetchall()
    db.close()
    return jsonify(rows)


# ==================== 物品 CRUD ====================

@app.route("/api/items", methods=["GET"])
def list_items():
    """物品列表，支持搜索和状态筛选"""
    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()

    sql = """
        SELECT i.*, c.name AS category_name, l.name AS location_name
        FROM items i
        LEFT JOIN categories c ON i.category_id = c.id
        LEFT JOIN locations l ON i.location_id = l.id
        WHERE 1=1
    """
    params = []
    if keyword:
        sql += " AND (i.name LIKE ? OR i.barcode LIKE ? OR i.brand LIKE ?)"
        kw = f"%{keyword}%"
        params.extend([kw, kw, kw])
    if status:
        sql += " AND i.status = ?"
        params.append(status)
    sql += " ORDER BY i.updated_at DESC LIMIT 200"

    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    db.close()

    # 处理日期和数值字段的序列化
    for r in rows:
        for k in ("purchase_price", "current_value", "sold_price"):
            if r.get(k) is not None:
                r[k] = float(r[k])
    return jsonify(rows)


@app.route("/api/items", methods=["POST"])
def create_item():
    """新增物品"""
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()
    tag_ids = data.pop("tag_ids", "") if isinstance(data, dict) else ""

    for fk in ("category_id", "location_id"):
        if data.get(fk) == "":
            data[fk] = None

    for f in ("purchase_price", "current_value", "sold_price"):
        if data.get(f) == "":
            data[f] = None
        elif data.get(f):
            data[f] = float(data[f])

    for f in ("purchase_date", "warranty_until", "produce_date",
               "expire_date", "opened_date"):
        if data.get(f) == "":
            data[f] = None

    # 图片上传
    cover_image = None
    file = request.files.get("cover_image")
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1] or ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        file.save(os.path.join(UPLOAD_DIR, filename))
        cover_image = f"/uploads/{filename}"

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO items (name, description, barcode, brand, model,
                    category_id, location_id, status, item_condition,
                    purchase_date, purchase_price, current_value, sold_price, purchase_from,
                    warranty_until, produce_date, expire_date, opened_date,
                    cover_image)
                VALUES (:name, :description, :barcode, :brand, :model,
                    :category_id, :location_id, :status, :item_condition,
                    :purchase_date, :purchase_price, :current_value, :sold_price, :purchase_from,
                    :warranty_until, :produce_date, :expire_date, :opened_date,
                    :cover_image)
            """, {
                "name": data.get("name"),
                "description": data.get("description"),
                "barcode": data.get("barcode"),
                "brand": data.get("brand"),
                "model": data.get("model"),
                "category_id": data.get("category_id"),
                "location_id": data.get("location_id"),
                "status": data.get("status", "在用"),
                "item_condition": data.get("item_condition", "良好"),
                "purchase_date": data.get("purchase_date"),
                "purchase_price": data.get("purchase_price"),
                "current_value": data.get("current_value"),
                "sold_price": data.get("sold_price"),
                "purchase_from": data.get("purchase_from"),
                "warranty_until": data.get("warranty_until"),
                "produce_date": data.get("produce_date"),
                "expire_date": data.get("expire_date"),
                "opened_date": data.get("opened_date"),
                "cover_image": cover_image,
            })
            item_id = cur.lastrowid

            if tag_ids:
                tag_list = [t.strip() for t in tag_ids.split(",") if t.strip()]
                for tid in tag_list:
                    cur.execute("INSERT INTO item_tags (item_id, tag_id) VALUES (?, ?)",
                                (item_id, int(tid)))

        db.commit()
        return jsonify({"success": True, "id": item_id}), 201
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


# ==================== 统计分析 ====================

@app.route("/api/stats/overview")
def stats_overview():
    """汇总概览"""
    db = get_db()
    with db.cursor() as cur:
        cur.execute("""
            SELECT
                COUNT(*) AS total_items,
                COALESCE(SUM(purchase_price), 0) AS total_spent,
                COALESCE(SUM(current_value), 0) AS total_value,
                COALESCE(SUM(purchase_price - current_value), 0) AS total_depreciation
            FROM items
            WHERE purchase_price IS NOT NULL
        """)
        row = cur.fetchone()
    db.close()
    total = float(row["total_spent"]) or 1
    row["total_spent"] = float(row["total_spent"])
    row["total_value"] = float(row["total_value"])
    row["total_depreciation"] = float(row["total_depreciation"])
    row["avg_depreciation_pct"] = round(row["total_depreciation"] / total * 100, 1)
    row["total_items"] = int(row["total_items"])
    return jsonify(row)


@app.route("/api/stats/spending")
def stats_spending():
    """支出分析：按月 + 按分类"""
    db = get_db()
    with db.cursor() as cur:
        # 按月支出趋势（近12个月）
        cur.execute("""
            SELECT strftime('%Y-%m', purchase_date) AS month,
                   COALESCE(SUM(purchase_price), 0) AS amount,
                   COUNT(*) AS cnt
            FROM items
            WHERE purchase_date IS NOT NULL AND purchase_price IS NOT NULL
            GROUP BY month ORDER BY month DESC LIMIT 12
        """)
        monthly = list(reversed(cur.fetchall()))
        for r in monthly:
            r["amount"] = float(r["amount"])

        # 按分类支出分布
        cur.execute("""
            SELECT COALESCE(c.name, '未分类') AS category,
                   COALESCE(SUM(i.purchase_price), 0) AS amount,
                   COUNT(*) AS cnt
            FROM items i
            LEFT JOIN categories c ON i.category_id = c.id
            WHERE i.purchase_price IS NOT NULL
            GROUP BY c.name ORDER BY amount DESC
        """)
        by_category = cur.fetchall()
        for r in by_category:
            r["amount"] = float(r["amount"])

    db.close()
    return jsonify({"monthly": monthly, "by_category": by_category})


@app.route("/api/stats/depreciation")
def stats_depreciation():
    """折旧分析"""
    db = get_db()
    with db.cursor() as cur:
        cur.execute("""
            SELECT i.name, i.brand, i.model,
                   i.category_id, i.purchase_price, i.current_value,
                   i.purchase_date
            FROM items i
            WHERE i.purchase_price IS NOT NULL
              AND i.purchase_date IS NOT NULL
              AND i.status NOT IN ('已丢弃', '已捐赠')
            ORDER BY i.purchase_price DESC
        """)
        rows = cur.fetchall()
    db.close()

    today = date.today()
    result = []
    for r in rows:
        pp = float(r["purchase_price"] or 0)
        cv = float(r["current_value"] or 0)
        pd = datetime.strptime(r["purchase_date"], "%Y-%m-%d").date()
        yrs = max((today - pd).days + 1, 1) / 365.25
        depr = pp - cv
        annual_rate = round(depr / pp / yrs * 100, 1) if pp > 0 else 0
        total_rate = round(depr / pp * 100, 1) if pp > 0 else 0
        result.append({
            "name": r["name"],
            "brand": r["brand"],
            "model": r["model"],
            "category_id": r["category_id"],
            "purchase_price": pp,
            "current_value": cv,
            "depreciation": round(depr, 2),
            "years_used": round(yrs, 1),
            "annual_depreciation_pct": annual_rate,
            "total_depreciation_pct": total_rate,
            "purchase_date": r["purchase_date"],
        })

    return jsonify(result)


@app.route("/api/stats/daily-cost")
def stats_daily_cost():
    """每日使用成本 = 购买价 / 已用天数"""
    db = get_db()
    with db.cursor() as cur:
        cur.execute("""
            SELECT i.name, i.brand, i.model, i.purchase_price, i.current_value, i.sold_price,
                   i.purchase_date, i.status,
                   i.category_id, COALESCE(c.name, '未分类') AS category_name
            FROM items i
            LEFT JOIN categories c ON i.category_id = c.id
            WHERE i.purchase_price IS NOT NULL AND i.purchase_price > 0
              AND i.purchase_date IS NOT NULL
              AND i.status NOT IN ('已丢弃', '已捐赠')
            ORDER BY i.purchase_price DESC
        """)
        rows = cur.fetchall()
    db.close()

    today = date.today()
    result = []
    for r in rows:
        pp = float(r["purchase_price"] or 0)
        cv = float(r["current_value"] or 0)
        sp = float(r["sold_price"] or 0) if r.get("sold_price") else None
        pd = datetime.strptime(r["purchase_date"], "%Y-%m-%d").date()
        days = max((today - pd).days + 1, 1)
        daily_cost = round(pp / days, 2)
        result.append({
            "name": r["name"],
            "brand": r["brand"],
            "model": r["model"],
            "category_id": r["category_id"],
            "category_name": r["category_name"],
            "purchase_price": pp,
            "current_value": cv,
            "sold_price": sp,
            "status": r["status"],
            "days_used": days,
            "years_used": round(days / 365.25, 1),
            "daily_cost": daily_cost,
            "purchase_date": r["purchase_date"],
        })

    return jsonify(result)


@app.route("/api/items/<int:item_id>", methods=["GET"])
def get_item(item_id):
    """获取单个物品详情（用于编辑）"""
    db = get_db()
    with db.cursor() as cur:
        cur.execute("""
            SELECT i.*, GROUP_CONCAT(it.tag_id) AS tag_ids
            FROM items i
            LEFT JOIN item_tags it ON i.id = it.item_id
            WHERE i.id = ? GROUP BY i.id
        """, (item_id,))
        row = cur.fetchone()
    db.close()
    if not row:
        return jsonify({"error": "物品不存在"}), 404
    for k in ("purchase_price", "current_value", "sold_price"):
        if row.get(k) is not None:
            row[k] = float(row[k])
    return jsonify(row)


@app.route("/api/items/<int:item_id>", methods=["PUT"])
def update_item(item_id):
    """编辑物品"""
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()
    tag_ids = data.pop("tag_ids", "") if isinstance(data, dict) else ""

    for fk in ("category_id", "location_id"):
        if data.get(fk) == "":
            data[fk] = None

    for f in ("purchase_price", "current_value", "sold_price"):
        if data.get(f) == "":
            data[f] = None
        elif data.get(f):
            data[f] = float(data[f])

    for f in ("purchase_date", "warranty_until", "produce_date",
               "expire_date", "opened_date"):
        if data.get(f) == "":
            data[f] = None

    # 图片上传
    file = request.files.get("cover_image")
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1] or ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        file.save(os.path.join(UPLOAD_DIR, filename))
        data["cover_image"] = f"/uploads/{filename}"

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                UPDATE items SET
                    name=:name, description=:description, barcode=:barcode,
                    brand=:brand, model=:model, category_id=:category_id,
                    location_id=:location_id, status=:status, item_condition=:item_condition,
                    purchase_date=:purchase_date, purchase_price=:purchase_price,
                    current_value=:current_value, sold_price=:sold_price,
                    purchase_from=:purchase_from, warranty_until=:warranty_until,
                    produce_date=:produce_date, expire_date=:expire_date,
                    opened_date=:opened_date,
                    updated_at=datetime('now','localtime')
                WHERE id=:id
            """, {
                "name": data.get("name"),
                "description": data.get("description"),
                "barcode": data.get("barcode"),
                "brand": data.get("brand"),
                "model": data.get("model"),
                "category_id": data.get("category_id"),
                "location_id": data.get("location_id"),
                "status": data.get("status", "在用"),
                "item_condition": data.get("item_condition", "良好"),
                "purchase_date": data.get("purchase_date"),
                "purchase_price": data.get("purchase_price"),
                "current_value": data.get("current_value"),
                "sold_price": data.get("sold_price"),
                "purchase_from": data.get("purchase_from"),
                "warranty_until": data.get("warranty_until"),
                "produce_date": data.get("produce_date"),
                "expire_date": data.get("expire_date"),
                "opened_date": data.get("opened_date"),
                "id": item_id,
            })
            # 单独处理封面（避免空值覆盖原图）
            if "cover_image" in data:
                cur.execute("UPDATE items SET cover_image=? WHERE id=?", (data["cover_image"], item_id))
            # 更新标签
            cur.execute("DELETE FROM item_tags WHERE item_id = ?", (item_id,))
            if tag_ids:
                tag_list = [t.strip() for t in tag_ids.split(",") if t.strip()]
                for tid in tag_list:
                    cur.execute("INSERT INTO item_tags (item_id, tag_id) VALUES (?, ?)",
                                (item_id, int(tid)))
        db.commit()
        return jsonify({"success": True, "id": item_id})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


# ==================== 删除物品 ====================

@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    """删除单个物品"""
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("DELETE FROM items WHERE id = ?", (item_id,))
            if cur.rowcount == 0:
                return jsonify({"success": False, "error": "物品不存在"}), 404
        db.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


@app.route("/api/items/batch-delete", methods=["POST"])
def batch_delete_items():
    """批量删除物品"""
    data = request.get_json()
    ids = data.get("ids", [])
    if not ids:
        return jsonify({"success": False, "error": "未提供要删除的物品ID"}), 400
    db = get_db()
    try:
        with db.cursor() as cur:
            placeholders = ",".join(["?"] * len(ids))
            cur.execute(f"DELETE FROM items WHERE id IN ({placeholders})", ids)
            deleted = cur.rowcount
        db.commit()
        return jsonify({"success": True, "deleted": deleted})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


# ==================== 心愿单 ====================

@app.route("/api/wishlist", methods=["GET"])
def list_wishlist():
    db = get_db()
    with db.cursor() as cur:
        cur.execute("""
            SELECT w.*, c.name AS category_name
            FROM wishlist w
            LEFT JOIN categories c ON w.category_id = c.id
            ORDER BY CASE w.priority
                WHEN '高' THEN 1 WHEN '中' THEN 2 WHEN '低' THEN 3
            END, w.created_at DESC
        """)
        rows = cur.fetchall()
    db.close()
    for r in rows:
        if r.get("estimated_price") is not None:
            r["estimated_price"] = float(r["estimated_price"])
    return jsonify(rows)


@app.route("/api/wishlist", methods=["POST"])
def create_wish():
    data = request.get_json()
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO wishlist (name, description, brand, model, category_id,
                    estimated_price, priority, purchase_url, note, status)
                VALUES (:name, :description, :brand, :model, :category_id,
                    :estimated_price, :priority, :purchase_url, :note, :status)
            """, data)
            wid = cur.lastrowid
        db.commit()
        return jsonify({"success": True, "id": wid}), 201
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


@app.route("/api/wishlist/<int:wid>", methods=["PUT"])
def update_wish(wid):
    data = request.get_json()
    db = get_db()
    try:
        with db.cursor() as cur:
            # 先获取现有数据，支持部分更新
            cur.execute("SELECT * FROM wishlist WHERE id=?", (wid,))
            existing = cur.fetchone()
            if not existing:
                return jsonify({"success": False, "error": "不存在"}), 404
            merged = dict(existing)
            merged.update({k: v for k, v in data.items() if v is not None or k in data})
            cur.execute("""
                UPDATE wishlist SET name=:name, description=:description,
                    brand=:brand, model=:model, category_id=:category_id,
                    estimated_price=:estimated_price, priority=:priority,
                    purchase_url=:purchase_url, note=:note, status=:status
                WHERE id=:id
            """, {**merged, "id": wid})
        db.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


@app.route("/api/wishlist/<int:wid>", methods=["DELETE"])
def delete_wish(wid):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("DELETE FROM wishlist WHERE id = ?", (wid,))
        db.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        db.close()


# ==================== 静态文件（上传的图片） ====================

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)


# ==================== 心跳检测（浏览器关闭后自动退出） ====================

import threading, time, webbrowser
from init_db import create_tables, seed_data

last_ping_time = time.time()

@app.route("/api/ping")
def ping():
    global last_ping_time
    last_ping_time = time.time()
    return jsonify({"ok": True, "t": last_ping_time})


def shutdown_monitor():
    """后台线程：60 秒无心跳则自动退出"""
    while True:
        time.sleep(10)
        if time.time() - last_ping_time > 60:
            os._exit(0)


def main():
    # 初始化数据库（首次自动建表+种子数据）
    create_tables()
    seed_data()
    print(f"数据库: SQLite → data/personal_items.db")
    print(f"访问: http://localhost:{SERVER_PORT}")
    print("关闭网页后 60 秒内自动退出")
    # 启动心跳检测线程
    t = threading.Thread(target=shutdown_monitor, daemon=True)
    t.start()
    # 打开浏览器（打包后 / 开发模式都适用）
    webbrowser.open(f"http://localhost:{SERVER_PORT}")
    app.run(debug=False, host=SERVER_HOST, port=SERVER_PORT)

if __name__ == "__main__":
    main()
