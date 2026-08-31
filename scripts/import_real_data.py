# -*- coding: utf-8 -*-
"""
将真实零售数据（消费明细 + 会员券明细）导入 MySQL chatbi 库。
替换之前的模拟数据，表结构适配真实数据字段。
"""
import sys
import pandas as pd
import pymysql
from datetime import datetime

sys.path.insert(0, ".")
from app.config import config

# 文件路径
CONSUMPTION_FILE = r"D:\电脑管家迁移文件\xwechat_files\wxid_hykqnubhs79h12_fcea\temp\RWTemp\2026-08\e3654a2e2c62d5c2ab5bcfe4aca6b5f2\8月消费明细).xlsx"
COUPON_FILE = r"D:\电脑管家迁移文件\xwechat_files\wxid_hykqnubhs79h12_fcea\temp\RWTemp\2026-08\e3654a2e2c62d5c2ab5bcfe4aca6b5f2\会员券明细表.xlsx"

# 会员等级映射
LEVEL_MAP = {
    "标准卡": 1, "普卡": 1, "普通卡": 1,
    "银卡": 2,
    "金卡": 3,
    "钻卡": 4, "钻石卡": 4, "黑卡": 4,
}


def get_conn():
    return pymysql.connect(
        host=config.DB_HOST, port=config.DB_PORT,
        user=config.DB_USER, password=config.DB_PASSWORD,
        database=config.DB_NAME, charset="utf8mb4",
        connect_timeout=10,
    )


def recreate_tables(conn):
    """删除旧表并重建适配真实数据的表结构"""
    cur = conn.cursor()
    # 删表（按依赖顺序）
    for t in ["coupons", "orders", "products", "members", "stores"]:
        cur.execute(f"DROP TABLE IF EXISTS {t}")

    # stores 门店表
    cur.execute("""
        CREATE TABLE stores (
            store_id VARCHAR(20) PRIMARY KEY COMMENT '门店编码',
            store_name VARCHAR(100) COMMENT '门店名称',
            region VARCHAR(20) COMMENT '大区名称',
            office VARCHAR(20) COMMENT '办事处名称'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='门店表'
    """)

    # members 会员表
    cur.execute("""
        CREATE TABLE members (
            member_id VARCHAR(20) PRIMARY KEY COMMENT '会员编号',
            member_level TINYINT COMMENT '会员等级 1标准卡 2银卡 3金卡 4钻卡',
            register_date DATE COMMENT '注册日期',
            register_channel VARCHAR(30) COMMENT '注册渠道',
            birthday DATE COMMENT '会员生日',
            member_status VARCHAR(10) COMMENT '会员状态',
            is_wecom_friend TINYINT DEFAULT 0 COMMENT '是否企微好友 1是 0否',
            store_id VARCHAR(20) COMMENT '所属门店编码',
            last_consume_date DATE COMMENT '最后一次消费日期',
            points INT DEFAULT 0 COMMENT '当前积分',
            growth_value INT DEFAULT 0 COMMENT '当前成长值',
            INDEX idx_level (member_level),
            INDEX idx_register (register_date),
            INDEX idx_store (store_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会员表'
    """)

    # products 商品/品类表
    cur.execute("""
        CREATE TABLE products (
            product_id INT AUTO_INCREMENT PRIMARY KEY,
            category VARCHAR(50) COMMENT '二类名称(品类)',
            avg_retail_price DECIMAL(10,2) COMMENT '平均零售价',
            INDEX idx_category (category)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品品类表'
    """)

    # orders 订单明细表（每行一条商品销售/退货记录）
    cur.execute("""
        CREATE TABLE orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id VARCHAR(50) COMMENT '订单号',
            member_id VARCHAR(20) COMMENT '会员编号',
            store_id VARCHAR(20) COMMENT '门店编码',
            category VARCHAR(50) COMMENT '商品品类(二类名称)',
            retail_price DECIMAL(10,2) COMMENT '零售价',
            discount VARCHAR(20) COMMENT '折扣',
            order_date DATE COMMENT '销售日期',
            order_amount DECIMAL(12,2) COMMENT '本期实收金额(退货为负)',
            data_type VARCHAR(10) COMMENT '数据类型 销售/退货',
            receipt_no VARCHAR(30) COMMENT '小票号',
            INDEX idx_order (order_id),
            INDEX idx_member (member_id),
            INDEX idx_store (store_id),
            INDEX idx_date (order_date),
            INDEX idx_category (category)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单明细表'
    """)

    # coupons 优惠券表
    cur.execute("""
        CREATE TABLE coupons (
            id INT AUTO_INCREMENT PRIMARY KEY,
            coupon_code VARCHAR(50) COMMENT '优惠券编码',
            coupon_name VARCHAR(100) COMMENT '优惠券名称',
            coupon_type VARCHAR(20) COMMENT '券类型',
            face_value DECIMAL(10,2) COMMENT '面值',
            status VARCHAR(10) COMMENT '状态 已消费/未使用/已过期',
            receive_channel VARCHAR(20) COMMENT '领取渠道',
            receive_date DATE COMMENT '领取日期',
            valid_from DATE COMMENT '生效日期',
            valid_to DATE COMMENT '截止日期',
            member_id VARCHAR(20) COMMENT '会员编号',
            member_level TINYINT COMMENT '会员等级',
            use_date DATE COMMENT '使用日期',
            receipt_no VARCHAR(30) COMMENT '使用小票号',
            order_amount DECIMAL(12,2) COMMENT '订单实付金额',
            use_store_id VARCHAR(20) COMMENT '使用店铺编码',
            use_store_name VARCHAR(100) COMMENT '使用店铺名称',
            trade_channel VARCHAR(20) COMMENT '交易渠道',
            INDEX idx_member (member_id),
            INDEX idx_status (status),
            INDEX idx_type (coupon_type),
            INDEX idx_use_date (use_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='优惠券表'
    """)
    conn.commit()
    print("[建表] 5张表已重建")


def parse_date(val):
    """安全解析日期"""
    if pd.isna(val) or val == "" or val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, pd.Timestamp):
        return val.date()
    try:
        return pd.to_datetime(val).date()
    except Exception:
        return None


def parse_float(val):
    """安全解析数值"""
    if pd.isna(val) or val == "" or val is None:
        return 0.0
    try:
        return float(val)
    except Exception:
        return 0.0


def parse_int(val):
    if pd.isna(val) or val == "" or val is None:
        return 0
    try:
        return int(float(val))
    except Exception:
        return 0


def import_stores_members_orders(conn, df):
    """从消费明细导入 stores / members / orders / products"""
    cur = conn.cursor()

    # ---- stores 去重 ----
    stores = df[["门店编码", "门店名称", "大区名称", "办事处名称"]].drop_duplicates(subset=["门店编码"])
    stores = stores.dropna(subset=["门店编码"])
    store_rows = []
    for _, r in stores.iterrows():
        sid = str(r["门店编码"]).strip()
        if not sid or sid == "nan":
            continue
        store_rows.append((
            sid,
            str(r.get("门店名称", "")) if pd.notna(r.get("门店名称")) else "",
            str(r.get("大区名称", "")) if pd.notna(r.get("大区名称")) else "",
            str(r.get("办事处名称", "")) if pd.notna(r.get("办事处名称")) else "",
        ))
    cur.executemany(
        "INSERT IGNORE INTO stores (store_id, store_name, region, office) VALUES (%s,%s,%s,%s)",
        store_rows,
    )
    print(f"[stores] 导入 {len(store_rows)} 家门店")

    # ---- members 去重（取最新注册信息）----
    members = df[["会员编号", "会员等级_当时", "注册日期", "注册渠道", "会员生日",
                   "会员状态", "是否企微好友", "所属门店编码"]].drop_duplicates(subset=["会员编号"])
    members = members.dropna(subset=["会员编号"])
    member_rows = []
    for _, r in members.iterrows():
        mid = str(r["会员编号"]).strip()
        if not mid or mid == "nan":
            continue
        level_raw = str(r.get("会员等级_当时", "")).strip() if pd.notna(r.get("会员等级_当时")) else ""
        level = LEVEL_MAP.get(level_raw, 1)
        wecom = 1 if str(r.get("是否企微好友", "")).strip() == "是" else 0
        sid = str(r.get("所属门店编码", "")).strip() if pd.notna(r.get("所属门店编码")) else None
        if sid and (sid == "nan" or not sid):
            sid = None
        member_rows.append((
            mid, level,
            parse_date(r.get("注册日期")),
            str(r.get("注册渠道", "")) if pd.notna(r.get("注册渠道")) else "",
            parse_date(r.get("会员生日")),
            str(r.get("会员状态", "")) if pd.notna(r.get("会员状态")) else "",
            wecom, sid,
            None,  # last_consume_date 后面更新
            0, 0,  # points, growth_value
        ))
    cur.executemany(
        """INSERT IGNORE INTO members
           (member_id, member_level, register_date, register_channel, birthday,
            member_status, is_wecom_friend, store_id, last_consume_date, points, growth_value)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        member_rows,
    )
    print(f"[members] 导入 {len(member_rows)} 个会员")

    # ---- products 品类去重 ----
    products = df[["二类名称", "零售价_当时"]].dropna(subset=["二类名称"])
    cat_stats = products.groupby("二类名称")["零售价_当时"].mean().reset_index()
    product_rows = []
    for _, r in cat_stats.iterrows():
        product_rows.append((
            str(r["二类名称"]).strip(),
            round(parse_float(r.get("零售价_当时")), 2),
        ))
    cur.executemany(
        "INSERT INTO products (category, avg_retail_price) VALUES (%s,%s)",
        product_rows,
    )
    print(f"[products] 导入 {len(product_rows)} 个品类")

    # ---- orders 订单明细 ----
    order_rows = []
    for _, r in df.iterrows():
        mid = str(r.get("会员编号", "")).strip() if pd.notna(r.get("会员编号")) else ""
        if not mid or mid == "nan":
            mid = None
        sid = str(r.get("门店编码", "")).strip() if pd.notna(r.get("门店编码")) else ""
        if not sid or sid == "nan":
            sid = None
        order_rows.append((
            str(r.get("订单号", "")) if pd.notna(r.get("订单号")) else "",
            mid, sid,
            str(r.get("二类名称", "")) if pd.notna(r.get("二类名称")) else "",
            parse_float(r.get("零售价_当时")),
            str(r.get("商品折扣_当时", "")) if pd.notna(r.get("商品折扣_当时")) else "",
            parse_date(r.get("销售日期")),
            parse_float(r.get("本期实收金额")),
            str(r.get("数据类型", "")) if pd.notna(r.get("数据类型")) else "",
            str(r.get("小票号", "")) if pd.notna(r.get("小票号")) else "",
        ))
    # 分批插入
    batch = 5000
    for i in range(0, len(order_rows), batch):
        cur.executemany(
            """INSERT INTO orders
               (order_id, member_id, store_id, category, retail_price, discount,
                order_date, order_amount, data_type, receipt_no)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            order_rows[i:i+batch],
        )
    print(f"[orders] 导入 {len(order_rows)} 条订单明细")

    # ---- 更新 members 最后消费日期 ----
    cur.execute("""
        UPDATE members m
        JOIN (SELECT member_id, MAX(order_date) AS last_date FROM orders
              WHERE member_id IS NOT NULL GROUP BY member_id) o
        ON m.member_id = o.member_id
        SET m.last_consume_date = o.last_date
    """)
    print("[members] 已更新最后消费日期")

    conn.commit()


def import_coupons(conn, df):
    """从会员券明细导入 coupons"""
    cur = conn.cursor()
    coupon_rows = []
    for _, r in df.iterrows():
        mid = str(r.get("会员编号", "")).strip() if pd.notna(r.get("会员编号")) else ""
        if not mid or mid == "nan":
            mid = None
        level_raw = str(r.get("会员等级_当前", "")).strip() if pd.notna(r.get("会员等级_当前")) else ""
        level = LEVEL_MAP.get(level_raw, 1)
        use_sid = str(r.get("使用店铺编号", "")).strip() if pd.notna(r.get("使用店铺编号")) else ""
        if not use_sid or use_sid == "nan":
            use_sid = None
        coupon_rows.append((
            str(r.get("优惠券编码", "")) if pd.notna(r.get("优惠券编码")) else "",
            str(r.get("优惠券名称", "")) if pd.notna(r.get("优惠券名称")) else "",
            str(r.get("券类型", "")) if pd.notna(r.get("券类型")) else "",
            parse_float(r.get("面值")),
            str(r.get("状态", "")) if pd.notna(r.get("状态")) else "",
            str(r.get("领取渠道", "")) if pd.notna(r.get("领取渠道")) else "",
            parse_date(r.get("领取日期")),
            parse_date(r.get("生效日期")),
            parse_date(r.get("截止日期")),
            mid, level,
            parse_date(r.get("使用日期")),
            str(r.get("小票号", "")) if pd.notna(r.get("小票号")) else "",
            parse_float(r.get("订单实付金额")),
            use_sid,
            str(r.get("使用店铺名称", "")) if pd.notna(r.get("使用店铺名称")) else "",
            str(r.get("交易渠道", "")) if pd.notna(r.get("交易渠道")) else "",
        ))
    batch = 5000
    for i in range(0, len(coupon_rows), batch):
        cur.executemany(
            """INSERT INTO coupons
               (coupon_code, coupon_name, coupon_type, face_value, status,
                receive_channel, receive_date, valid_from, valid_to,
                member_id, member_level, use_date, receipt_no, order_amount,
                use_store_id, use_store_name, trade_channel)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            coupon_rows[i:i+batch],
        )
    print(f"[coupons] 导入 {len(coupon_rows)} 条优惠券记录")
    conn.commit()


def verify(conn):
    """验证导入结果"""
    cur = conn.cursor()
    print("\n" + "=" * 50)
    print("数据验证:")
    for table in ["stores", "members", "products", "orders", "coupons"]:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        cnt = cur.fetchone()[0]
        print(f"  {table}: {cnt} 行")
    # 订单金额统计
    cur.execute("SELECT data_type, COUNT(*), ROUND(SUM(order_amount),2) FROM orders GROUP BY data_type")
    print("\n  订单按类型:")
    for row in cur.fetchall():
        print(f"    {row[0]}: {row[1]}条, 金额{row[2]}")
    # 会员等级分布
    cur.execute("SELECT member_level, COUNT(*) FROM members GROUP BY member_level ORDER BY member_level")
    print("\n  会员等级分布:")
    for row in cur.fetchall():
        print(f"    等级{row[0]}: {row[1]}人")
    # 时间范围
    cur.execute("SELECT MIN(order_date), MAX(order_date) FROM orders")
    row = cur.fetchone()
    print(f"\n  订单日期范围: {row[0]} ~ {row[1]}")


def main():
    print("读取消费明细...")
    df_consume = pd.read_excel(CONSUMPTION_FILE, sheet_name="公司销售数据")
    print(f"  {len(df_consume)} 行")

    print("读取会员券明细...")
    df_coupon = pd.read_excel(COUPON_FILE, sheet_name="sheet1")
    print(f"  {len(df_coupon)} 行")

    conn = get_conn()
    try:
        recreate_tables(conn)
        import_stores_members_orders(conn, df_consume)
        import_coupons(conn, df_coupon)
        verify(conn)
    finally:
        conn.close()
    print("\n[完成] 真实数据导入成功")


if __name__ == "__main__":
    main()
