"""
数据库初始化 — SQLite 版本
运行: python init_db.py
"""
import os
from db import get_db


def create_tables():
    """创建所有数据表"""
    db = get_db()
    with db.cursor() as cur:
        # 1. 分类表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                parent_id   INTEGER DEFAULT NULL,
                sort_order  INTEGER DEFAULT 0,
                created_at  TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE SET NULL
            )
        """)

        # 2. 位置表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS locations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                parent_id   INTEGER DEFAULT NULL,
                sort_order  INTEGER DEFAULT 0,
                created_at  TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (parent_id) REFERENCES locations(id) ON DELETE SET NULL
            )
        """)

        # 3. 标签表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                created_at  TEXT DEFAULT (datetime('now','localtime'))
            )
        """)

        # 4. 物品主表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                description     TEXT,
                barcode         TEXT,
                brand           TEXT,
                model           TEXT,
                category_id     INTEGER,
                location_id     INTEGER,
                status          TEXT NOT NULL DEFAULT '在用',
                item_condition  TEXT NOT NULL DEFAULT '良好',
                purchase_date   TEXT,
                purchase_price  REAL,
                current_value   REAL,
                sold_price      REAL,
                purchase_from   TEXT,
                warranty_until  TEXT,
                produce_date    TEXT,
                expire_date     TEXT,
                opened_date     TEXT,
                cover_image     TEXT,
                created_at      TEXT DEFAULT (datetime('now','localtime')),
                updated_at      TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
                FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE SET NULL
            )
        """)

        # 索引
        cur.execute("CREATE INDEX IF NOT EXISTS idx_items_status ON items(status)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_items_category ON items(category_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_items_location ON items(location_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_items_expire ON items(expire_date)")

        # 5. 物品-标签关联表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS item_tags (
                item_id INTEGER NOT NULL,
                tag_id  INTEGER NOT NULL,
                PRIMARY KEY (item_id, tag_id),
                FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id)  REFERENCES tags(id)  ON DELETE CASCADE
            )
        """)

        # 6. 附件表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS attachments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id     INTEGER NOT NULL,
                file_name   TEXT NOT NULL,
                file_path   TEXT NOT NULL,
                file_type   TEXT,
                created_at  TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
            )
        """)

        # 7. 借出记录表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lend_logs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id         INTEGER NOT NULL,
                borrower        TEXT NOT NULL,
                lent_date       TEXT NOT NULL,
                expected_return TEXT,
                actual_return   TEXT,
                note            TEXT,
                created_at      TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_lend_item ON lend_logs(item_id)")

        # 8. 维护记录表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id     INTEGER NOT NULL,
                date        TEXT NOT NULL,
                cost        REAL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
            )
        """)

        # 9. 心愿单表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS wishlist (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                description     TEXT,
                brand           TEXT,
                model           TEXT,
                category_id     INTEGER,
                estimated_price REAL,
                priority        TEXT DEFAULT '中',
                purchase_url    TEXT,
                note            TEXT,
                status          TEXT DEFAULT '想要',
                created_at      TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
            )
        """)

    db.commit()
    db.close()
    print("所有数据表已创建（SQLite）")


def seed_data():
    """插入初始分类、子分类、省市区位置"""
    db = get_db()
    with db.cursor() as cur:
        # ====== 主分类 ======
        main_cats = [
            ('电子产品', 0), ('衣物', 0), ('书籍', 0),
            ('证件', 0), ('日用品', 0), ('收藏品', 0),
            ('房产', 10), ('车辆', 20),
        ]
        for name, sort in main_cats:
            cur.execute(
                "INSERT OR IGNORE INTO categories (name, sort_order) VALUES (?, ?)",
                (name, sort)
            )

        # ====== 子分类（通过名称查父分类 ID）=====
        sub_cats = [
            # 电子产品
            ('手机', '电子产品', 1),
            ('电脑', '电子产品', 2),
            ('平板电脑', '电子产品', 3),
            ('耳机/音箱', '电子产品', 4),
            ('智能穿戴', '电子产品', 5),
            ('相机/摄像机', '电子产品', 6),
            ('游戏机', '电子产品', 7),
            ('智能家居', '电子产品', 8),
            ('其他电子产品', '电子产品', 9),
            # 衣物
            ('上衣', '衣物', 1),
            ('裤装', '衣物', 2),
            ('鞋类', '衣物', 3),
            ('外套/羽绒服', '衣物', 4),
            ('配饰', '衣物', 5),
            ('其他衣物', '衣物', 6),
            # 书籍
            ('文学/小说', '书籍', 1),
            ('科技/编程', '书籍', 2),
            ('教育/考试', '书籍', 3),
            ('生活/健康', '书籍', 4),
            ('其他书籍', '书籍', 5),
            # 证件
            ('身份证', '证件', 1),
            ('护照', '证件', 2),
            ('驾驶证', '证件', 3),
            ('银行卡', '证件', 4),
            ('其他证件', '证件', 5),
            # 日用品
            ('厨房用品', '日用品', 1),
            ('洗护用品', '日用品', 2),
            ('家居装饰', '日用品', 3),
            ('工具/五金', '日用品', 4),
            ('其他日用品', '日用品', 5),
            # 收藏品
            ('手办/模型', '收藏品', 1),
            ('纪念品', '收藏品', 2),
            ('艺术品', '收藏品', 3),
            ('其他收藏品', '收藏品', 4),
        ]
        for name, parent_name, sort in sub_cats:
            cur.execute("SELECT id FROM categories WHERE name = ?", (parent_name,))
            row = cur.fetchone()
            if row:
                cur.execute(
                    "INSERT OR IGNORE INTO categories (name, parent_id, sort_order) VALUES (?, ?, ?)",
                    (name, row["id"], sort)
                )

        # ====== 省市区位置 ======
        # 省份/直辖市/自治区列表
        provinces = [
            '北京市', '天津市', '上海市', '重庆市',
            '河北省', '山西省', '辽宁省', '吉林省', '黑龙江省',
            '江苏省', '浙江省', '安徽省', '福建省', '江西省', '山东省',
            '河南省', '湖北省', '湖南省',
            '广东省', '海南省', '四川省', '贵州省', '云南省',
            '陕西省', '甘肃省', '青海省', '台湾省',
            '内蒙古自治区', '广西壮族自治区', '西藏自治区',
            '宁夏回族自治区', '新疆维吾尔自治区',
            '香港特别行政区', '澳门特别行政区',
        ]
        for i, name in enumerate(provinces):
            cur.execute(
                "INSERT OR IGNORE INTO locations (name, sort_order) VALUES (?, ?)",
                (name, (i + 1) * 10)
            )

        # 主要城市（通过名称查省份 ID 作为 parent_id）
        cities = {
            '北京市': ['东城区', '西城区', '朝阳区', '海淀区', '丰台区', '石景山区',
                       '通州区', '大兴区', '顺义区', '昌平区', '房山区'],
            '上海市': ['黄浦区', '徐汇区', '长宁区', '静安区', '普陀区',
                       '浦东新区', '闵行区', '宝山区', '嘉定区', '松江区'],
            '广州市': ['天河区', '越秀区', '海珠区', '荔湾区', '白云区',
                       '番禺区', '黄埔区', '花都区', '南沙区'],
            '深圳市': ['南山区', '福田区', '罗湖区', '宝安区', '龙岗区',
                       '龙华区', '坪山区', '光明区'],
            '杭州市': ['西湖区', '上城区', '拱墅区', '滨江区', '萧山区', '余杭区'],
            '成都市': ['锦江区', '青羊区', '金牛区', '武侯区', '成华区', '高新区'],
            '武汉市': ['武昌区', '江汉区', '江岸区', '硚口区', '洪山区'],
            '南京市': ['玄武区', '秦淮区', '建邺区', '鼓楼区', '栖霞区', '江宁区'],
            '苏州市': ['姑苏区', '吴中区', '相城区', '吴江区', '虎丘区', '苏州工业园区'],
            '天津市': ['和平区', '河东区', '河西区', '南开区', '河北区', '滨海新区'],
            '重庆市': ['渝中区', '江北区', '南岸区', '沙坪坝区', '九龙坡区', '渝北区'],
        }
        # 省直辖市区
        province_cities = {
            '广东省': ['广州市', '深圳市', '珠海市', '汕头市', '佛山市', '东莞市',
                       '中山市', '惠州市', '江门市', '湛江市', '茂名市', '肇庆市'],
            '浙江省': ['杭州市', '宁波市', '温州市', '嘉兴市', '湖州市', '绍兴市',
                       '金华市', '台州市', '义乌市'],
            '江苏省': ['南京市', '苏州市', '无锡市', '常州市', '南通市', '徐州市',
                       '扬州市', '镇江市', '盐城市'],
            '四川省': ['成都市', '绵阳市', '德阳市', '宜宾市', '南充市', '泸州市'],
            '湖北省': ['武汉市', '宜昌市', '襄阳市', '荆州市', '十堰市'],
            '山东省': ['济南市', '青岛市', '烟台市', '潍坊市', '临沂市', '淄博市', '威海市'],
            '福建省': ['福州市', '厦门市', '泉州市', '漳州市', '莆田市'],
            '河南省': ['郑州市', '洛阳市', '开封市', '新乡市', '南阳市'],
            '湖南省': ['长沙市', '株洲市', '湘潭市', '衡阳市', '岳阳市'],
            '河北省': ['石家庄市', '唐山市', '保定市', '邯郸市', '秦皇岛市'],
            '陕西省': ['西安市', '咸阳市', '宝鸡市', '延安市'],
            '辽宁省': ['沈阳市', '大连市', '鞍山市', '锦州市'],
            '安徽省': ['合肥市', '芜湖市', '马鞍山市', '黄山市'],
            '江西省': ['南昌市', '九江市', '赣州市', '景德镇市'],
            '云南省': ['昆明市', '大理市', '丽江市', '曲靖市'],
            '广西壮族自治区': ['南宁市', '桂林市', '柳州市', '北海市'],
            '香港特别行政区': ['香港岛', '九龙', '新界'],
            '澳门特别行政区': ['澳门半岛', '氹仔岛', '路环岛'],
        }

        for parent_name, city_list in province_cities.items():
            cur.execute("SELECT id FROM locations WHERE name = ?", (parent_name,))
            prow = cur.fetchone()
            if prow:
                for i, city in enumerate(city_list):
                    cur.execute(
                        "INSERT OR IGNORE INTO locations (name, parent_id, sort_order) VALUES (?, ?, ?)",
                        (city, prow["id"], (i + 1) * 10)
                    )

        for parent_name, district_list in cities.items():
            cur.execute("SELECT id FROM locations WHERE name = ?", (parent_name,))
            prow = cur.fetchone()
            if not prow:
                # 尝试在 provinces 中找
                cur.execute("SELECT id FROM locations WHERE name = ? AND parent_id IS NULL", (parent_name,))
                prow = cur.fetchone()
            if prow:
                # 先确保城市本身在位置表中
                for i, dist in enumerate(district_list):
                    cur.execute(
                        "INSERT OR IGNORE INTO locations (name, parent_id, sort_order) VALUES (?, ?, ?)",
                        (dist, prow["id"], (i + 1) * 10)
                    )

    db.commit()
    db.close()
    print("分类数据（含子分类）和省市区位置已插入")


def main():
    try:
        create_tables()
        seed_data()
        print(f"\n[OK] 数据库初始化完成（SQLite）")
        from config import DB_PATH
        print(f"数据文件: {DB_PATH}")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        raise


if __name__ == "__main__":
    main()
