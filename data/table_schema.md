# 数据库表结构说明（ChatBI 零售会员数据分析）

> 本文档是 LLM 生成 SQL 的唯一 schema 参考，必须严格依据以下表结构生成查询。

## 数据库：chatbi（MySQL 8.0）

---

## 1. members 会员表（16,248 条）

| 字段 | 类型 | 说明 |
|------|------|------|
| member_id | VARCHAR(20) | 会员编号（主键） |
| member_level | TINYINT | 会员等级：1=标准卡, 2=银卡, 3=金卡, 4=钻卡 |
| register_date | DATE | 注册日期 |
| register_channel | VARCHAR(30) | 注册渠道（如：小程序商城、直营、微商城等） |
| birthday | DATE | 会员生日 |
| member_status | VARCHAR(10) | 会员状态（正常/冻结等） |
| is_wecom_friend | TINYINT | 是否企微好友：1=是, 0=否 |
| store_id | VARCHAR(20) | 所属门店编码（关联 stores.store_id） |
| last_consume_date | DATE | 最后一次消费日期 |
| points | INT | 当前积分 |
| growth_value | INT | 当前成长值 |

---

## 2. stores 门店表（212 条）

| 字段 | 类型 | 说明 |
|------|------|------|
| store_id | VARCHAR(20) | 门店编码（主键） |
| store_name | VARCHAR(100) | 门店名称 |
| region | VARCHAR(20) | 大区名称（如：东北区、华北区、华东区等） |
| office | VARCHAR(20) | 办事处名称（城市级，如：哈尔滨、北京、上海等） |

---

## 3. products 商品品类表（50 条）

| 字段 | 类型 | 说明 |
|------|------|------|
| product_id | INT | 自增主键 |
| category | VARCHAR(50) | 二类名称/品类（如：休闲裤、西装、衬衫、T恤等） |
| avg_retail_price | DECIMAL(10,2) | 该品类平均零售价 |

---

## 4. orders 订单明细表（57,893 条）

> 每行代表一条商品级销售/退货记录，同一个订单号可能有多行（多商品）。

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| order_id | VARCHAR(50) | 订单号 |
| member_id | VARCHAR(20) | 会员编号（关联 members.member_id，可能为 NULL 表示非会员） |
| store_id | VARCHAR(20) | 门店编码（关联 stores.store_id） |
| category | VARCHAR(50) | 商品品类（关联 products.category） |
| retail_price | DECIMAL(10,2) | 零售价（吊牌价） |
| discount | VARCHAR(20) | 折扣（如：原价、7折等） |
| order_date | DATE | 销售日期 |
| order_amount | DECIMAL(12,2) | 本期实收金额（**退货为负数**） |
| data_type | VARCHAR(10) | 数据类型：销售 / 退货 |
| receipt_no | VARCHAR(30) | 小票号 |

### ⚠️ 关键注意事项
1. **净销售额 = 销售金额 + 退货金额**（退货金额本身是负数，直接 SUM 即可），即 `SUM(order_amount)` 就是净销售额
2. **只算销售**：加 `WHERE data_type = '销售'`
3. **只算退货**：加 `WHERE data_type = '退货'`
4. **订单去重计数**：用 `COUNT(DISTINCT order_id)`，因为同一订单可能有多条商品明细
5. **客单价**：净销售额 / 有消费的去重会员数（或去重订单数）
6. **当前数据时间范围**：2026-08-01 至 2026-08-30（8月数据）

---

## 5. coupons 优惠券表（12,573 条）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 自增主键 |
| coupon_code | VARCHAR(50) | 优惠券编码 |
| coupon_name | VARCHAR(100) | 优惠券名称（如：300元贵宾券、生日券、盲盒机88元专享券等） |
| coupon_type | VARCHAR(20) | 券类型（抵扣券/现金券等） |
| face_value | DECIMAL(10,2) | 面值（元） |
| status | VARCHAR(10) | 状态：已消费 / 未使用 / 已过期 |
| receive_channel | VARCHAR(20) | 领取渠道（线上/线下等） |
| receive_date | DATE | 领取日期 |
| valid_from | DATE | 生效日期 |
| valid_to | DATE | 截止日期 |
| member_id | VARCHAR(20) | 会员编号（关联 members.member_id） |
| member_level | TINYINT | 会员等级（1-4） |
| use_date | DATE | 使用日期（未使用则为 NULL） |
| receipt_no | VARCHAR(30) | 使用小票号 |
| order_amount | DECIMAL(12,2) | 使用该券的订单实付金额 |
| use_store_id | VARCHAR(20) | 使用店铺编码 |
| use_store_name | VARCHAR(100) | 使用店铺名称 |
| trade_channel | VARCHAR(20) | 交易渠道（直营/微商城等） |

### ⚠️ 优惠券分析注意事项
1. **核销率**：已消费券数 / 总发放券数，即 `SUM(CASE WHEN status='已消费' THEN 1 ELSE 0 END) / COUNT(*)`
2. **券带动销售**：已消费券的 `order_amount` 之和
3. **券类型识别**：通过 `coupon_name` 关键词判断，如含"生日"=生日券、含"贵宾"=贵宾券、含"盲盒"=盲盒券
4. **未使用**：`status != '已消费'` 或 `use_date IS NULL`

---

## 常用关联关系

```
orders.member_id  → members.member_id    （多对一）
orders.store_id   → stores.store_id      （多对一）
orders.category   → products.category    （多对一，字符串关联）
coupons.member_id → members.member_id    （多对一）
members.store_id  → stores.store_id      （多对一）
coupons.use_store_id → stores.store_id   （多对一）
```

## 常用分析维度

- **时间维度**：order_date（按日/周/月）
- **会员维度**：member_level（等级）、register_channel（渠道）、is_wecom_friend（企微）
- **门店维度**：region（大区）、office（办事处/城市）、store_id（门店）
- **商品维度**：category（品类）
- **券维度**：coupon_name（券名称/类型）、status（状态）
