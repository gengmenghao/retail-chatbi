# -*- coding: utf-8 -*-
"""
ChatBI 零售会员模拟数据生成脚本
生成逻辑：
  - 会员等级分布：普通60% / 银卡25% / 金卡12% / 黑金3%
  - 高等级会员：消费频次更高、客单价更高、复购周期更短
  - 部分会员定制消费占比高（>=70%）
  - 订单分布在近12个月（2025-09 ~ 2026-08）
"""
import random
import datetime
import pymysql

# ---------- 配置 ----------
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "database": "chatbi",
    "charset": "utf8mb4",
}

MEMBER_COUNT = 500
TODAY = datetime.date(2026, 8, 31)

# ---------- 门店 ----------
REGIONS = ["华北", "华东", "华南", "西南", "华中"]
CITIES = {
    "华北": ["北京", "天津", "石家庄", "太原"],
    "华东": ["上海", "杭州", "南京", "苏州"],
    "华南": ["广州", "深圳", "福州", "厦门"],
    "西南": ["成都", "重庆", "昆明"],
    "华中": ["武汉", "长沙", "郑州"],
}
STORE_COUNT = 20


def gen_stores():
    stores = []
    used_codes = set()
    for i in range(STORE_COUNT):
        region = random.choice(REGIONS)
        city = random.choice(CITIES[region])
        while True:
            code = f"ST{i+1:03d}"
            if code not in used_codes:
                used_codes.add(code)
                break
        name = f"{city}{region}旗舰店{i+1}" if i % 4 == 0 else f"{city}{region}分店{i+1}"
        open_date = TODAY - datetime.timedelta(days=random.randint(200, 1500))
        is_blindbox = 1 if i < 5 else 0  # 前5家是盲盒机门店
        stores.append((code, name, region, city, open_date, is_blindbox))
    return stores


# ---------- 商品 ----------
CATEGORIES = ["西服", "衬衫", "夹克", "裤装", "大衣", "配饰"]
PRODUCT_TEMPLATES = {
    "西服": ["经典商务西服", "轻奢羊毛西服", "修身版西服", "定制西装", "亚麻休闲西服"],
    "衬衫": ["免烫商务衬衫", "法式衬衫", "牛津纺衬衫", "真丝衬衫", "定制衬衫"],
    "夹克": ["商务夹克", "休闲夹克", "皮夹克", "工装夹克"],
    "裤装": ["西裤", "休闲裤", "牛仔裤", "羊毛裤"],
    "大衣": ["羊毛大衣", "羊绒大衣", "风衣", "羽绒大衣"],
    "配饰": ["领带", "皮带", "袖扣", "围巾", "皮鞋", "公文包"],
}


def gen_products():
    products = []
    pid = 1
    for cat, names in PRODUCT_TEMPLATES.items():
        for name in names:
            price_base = {
                "西服": (1800, 12000), "衬衫": (400, 2500), "夹克": (900, 6000),
                "裤装": (500, 4000), "大衣": (1500, 15000), "配饰": (200, 2000),
            }[cat]
            price = round(random.uniform(*price_base), 2)
            price = round(price / 100) * 100 + 99  # 接近整数
            cost = round(price * random.uniform(0.35, 0.55), 2)
            is_customized = 1 if "定制" in name or "西装" in name else 0
            stock = random.randint(20, 300)
            sale_status = 1 if random.random() > 0.08 else 0
            products.append((pid, f"{cat}·{name}", cat, price, cost, is_customized, stock, sale_status))
            pid += 1
    return products


# ---------- 会员 ----------
SURNAMES = list("张王李赵刘陈杨黄周吴徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾")
GIVEN_NAMES = list("伟芳娜秀英敏静丽强磊军洋勇艳杰娟涛明超霞平刚桂英华玉萍红兰锋强涛辉")


def gen_members():
    members = []
    for mid in range(1, MEMBER_COUNT + 1):
        surname = random.choice(SURNAMES)
        given = "".join(random.sample(GIVEN_NAMES, 2))
        name = surname + given
        phone = f"1{random.choice('35789')}{''.join(str(random.randint(0,9)) for _ in range(9))}"
        gender = random.choice([1, 2, 1, 1, 2])
        r = random.random()
        if r < 0.60:
            level = 1
        elif r < 0.85:
            level = 2
        elif r < 0.97:
            level = 3
        else:
            level = 4

        # 注册时间：2023-2026
        days_back = random.randint(100, 1100)
        register_date = TODAY - datetime.timedelta(days=days_back)

        # 累计消费金额按等级递增
        level_factor = {1: 1500, 2: 8000, 3: 30000, 4: 80000}[level]
        total = round(random.uniform(0.3, 2.5) * level_factor, 2)

        # 最近消费日期：活跃会员近期有消费
        if random.random() < 0.75:
            last_consume = TODAY - datetime.timedelta(days=random.randint(1, 60))
            is_active = 1
        else:
            last_consume = TODAY - datetime.timedelta(days=random.randint(90, 300))
            is_active = 0

        members.append((mid, name, phone, gender, level, register_date, None, total, last_consume, is_active))
    return members


# ---------- 订单 ----------
def gen_orders(members, products, stores):
    orders = []
    store_ids = [s[0] for s in stores]
    order_id = 1
    base_date = TODAY - datetime.timedelta(days=365)

    for mid, *mrest in members:
        level = mrest[3]
        # 不同等级会员订单数不同
        if level == 1:
            n = random.randint(0, 3)
        elif level == 2:
            n = random.randint(3, 8)
        elif level == 3:
            n = random.randint(8, 18)
        else:
            n = random.randint(18, 40)

        for _ in range(n):
            product = random.choice(products)
            store_id = random.choice(store_ids)
            # 订单日期在注册之后
            reg_date = mrest[4]
            day_span = max(1, (TODAY - reg_date).days)
            order_date = reg_date + datetime.timedelta(days=random.randint(0, day_span - 1))
            order_date = min(order_date, TODAY)
            if order_date < base_date:
                order_date = base_date + datetime.timedelta(days=random.randint(0, (TODAY - base_date).days))

            # 高等级会员客单价高
            if level == 4:
                qty = random.randint(2, 5)
            elif level == 3:
                qty = random.randint(1, 3)
            else:
                qty = random.randint(1, 2)
            amount = round(product[3] * qty * random.uniform(0.9, 1.1), 2)

            order_no = f"NO{order_id:08d}"
            order_source = random.choice(["门店", "门店", "门店", "小程序", "小程序", "直播", "导购企微"])
            orders.append((order_id, order_no, mid, product[0], store_id, amount, qty,
                           order_date, 1, order_source))
            order_id += 1

    # 补充随机订单让数据更丰富（部分会员0-1单也补一些）
    return orders


# ---------- 优惠券 ----------
def gen_coupons(members, orders):
    coupons = []
    coupon_id = 1
    types = ["生日券", "贵宾券", "新人券", "复购券"]
    type_amount = {"生日券": (200, 500), "贵宾券": (100, 300), "新人券": (50, 100), "复购券": (150, 400)}

    for mid, *mrest in members:
        level = mrest[3]
        # 高等级会员券更多
        n_coupons = random.randint(1, 3 + level * 2)
        for _ in range(n_coupons):
            ctype = random.choice(types)
            lo, hi = type_amount[ctype]
            face = round(random.randint(lo, hi) / 50) * 50
            issue_date = TODAY - datetime.timedelta(days=random.randint(5, 200))
            expire_date = issue_date + datetime.timedelta(days=random.randint(30, 90))
            r = random.random()
            if r < 0.35:
                status = 1  # 已核销
                use_date = issue_date + datetime.timedelta(days=random.randint(1, (expire_date - issue_date).days))
            elif r < 0.75:
                status = 0  # 未使用
                use_date = None
            else:
                status = 2  # 已过期
                use_date = None
            coupons.append((coupon_id, ctype, f"{ctype}{face}元券", face, mid,
                            issue_date, expire_date, use_date, status, None))
            coupon_id += 1
    return coupons


# ---------- 会员标签 ----------
def gen_member_tags(members):
    tags = []
    for mid, *mrest in members:
        level = mrest[3]
        # 定制消费占比
        if level >= 3 and random.random() < 0.7:
            customized_ratio = round(random.uniform(0.70, 0.95), 2)
        elif level == 2 and random.random() < 0.4:
            customized_ratio = round(random.uniform(0.70, 0.85), 2)
        else:
            customized_ratio = round(random.uniform(0.05, 0.55), 2)

        tag_pool = []
        if customized_ratio >= 0.70:
            tag_pool.append("定制会员")
        if level >= 3:
            tag_pool.append("高价值会员")
        last_consume = mrest[7]
        if last_consume and (TODAY - last_consume).days > 90:  # 最近消费超90天
            tag_pool.append("沉睡会员")
        if (TODAY - mrest[4]).days < 90:
            tag_pool.append("新客")
        if not tag_pool:
            tag_pool.append("普通会员")

        for tag in tag_pool:
            tags.append((mid, tag, None, customized_ratio, TODAY))
    return tags


def main():
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    # 清空所有表，保证可重复执行
    print("清空旧数据...")
    cur.execute("SET FOREIGN_KEY_CHECKS=0")
    for table in ["orders", "coupons", "member_tags", "members", "products", "stores"]:
        cur.execute(f"TRUNCATE TABLE {table}")
    cur.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit()

    print("生成门店...")
    stores = gen_stores()
    cur.executemany(
        "INSERT INTO stores (store_id, store_name, region, city, open_date, is_blindbox) "
        "VALUES (%s,%s,%s,%s,%s,%s)", stores)

    print("生成商品...")
    products = gen_products()
    cur.executemany(
        "INSERT INTO products (product_id, product_name, category, price, cost, is_customized, stock, sale_status) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", products)

    print("生成会员...")
    members = gen_members()
    cur.executemany(
        "INSERT INTO members (member_id, name, phone, gender, member_level, register_date, register_store, "
        "total_consumption, last_consume_date, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        members)

    print("生成订单...")
    orders = gen_orders(members, products, stores)
    cur.executemany(
        "INSERT INTO orders (order_id, order_no, member_id, product_id, store_id, order_amount, order_qty, "
        "order_date, pay_status, order_source) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", orders)

    print("生成优惠券...")
    coupons = gen_coupons(members, orders)
    cur.executemany(
        "INSERT INTO coupons (coupon_id, coupon_type, coupon_name, face_value, member_id, issue_date, "
        "expire_date, use_date, status, order_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", coupons)

    print("生成会员标签...")
    tags = gen_member_tags(members)
    cur.executemany(
        "INSERT INTO member_tags (member_id, tag_name, tag_value, customized_ratio, update_date) "
        "VALUES (%s,%s,%s,%s,%s)", tags)

    conn.commit()

    # 统计
    for table in ["stores", "products", "members", "orders", "coupons", "member_tags"]:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"{table}: {cur.fetchone()[0]} 条")

    # 回填会员累计消费
    cur.execute("""
        UPDATE members m SET total_consumption = (
            SELECT COALESCE(SUM(order_amount),0) FROM orders o WHERE o.member_id = m.member_id
        )
    """)
    conn.commit()

    # 回填核销券关联订单
    cur.execute("""
        UPDATE coupons c SET order_id = (
            SELECT o.order_id FROM orders o WHERE o.member_id = c.member_id AND o.order_date BETWEEN c.use_date AND DATE_ADD(c.use_date, INTERVAL 1 DAY) LIMIT 1
        ) WHERE c.status = 1
    """)
    conn.commit()

    cur.close()
    conn.close()
    print("模拟数据生成完成!")


if __name__ == "__main__":
    main()
