# 零售会员业务指标口径说明

> 本文档是 ChatBI 的 RAG 知识库来源，所有指标计算必须严格遵循以下口径。
> 数据库表结构详见 data/table_schema.md。

## 指标 1：净销售额

- **定义**：统计周期内所有销售订单的实收金额减去退货金额
- **计算公式**：`SUM(order_amount)`（order_amount 中退货记录本身为负数，直接求和即为净额）
- **数据来源**：orders 表
- **注意**：不需要单独加 WHERE data_type='销售'，因为退货金额为负，SUM 自动抵扣；如需单独看销售口径则加 `WHERE data_type='销售'`
- **示例 SQL**：`SELECT SUM(order_amount) AS 净销售额 FROM orders WHERE order_date BETWEEN '2026-08-01' AND '2026-08-31'`

## 指标 2：会员数

- **定义**：统计周期内的注册会员总数或新增会员数
- **总会员数**：`SELECT COUNT(*) FROM members`
- **新增会员数**：`SELECT COUNT(*) FROM members WHERE register_date BETWEEN [起始] AND [结束]`
- **数据来源**：members 表

## 指标 3：会员复购率

- **定义**：统计周期内有消费的会员中，消费次数≥2次的会员占比
- **计算公式**：`消费≥2次的会员数 / 有消费会员数 × 100%`
- **数据来源**：orders 表（按 member_id 分组统计 DISTINCT order_id 数量）
- **注意**：消费次数按去重订单号 COUNT(DISTINCT order_id) 计算，因为同一订单可能有多条商品明细
- **示例 SQL**：
  ```sql
  SELECT 
    COUNT(CASE WHEN order_cnt >= 2 THEN 1 END) AS 复购会员数,
    COUNT(*) AS 有消费会员数,
    ROUND(COUNT(CASE WHEN order_cnt >= 2 THEN 1 END) / COUNT(*) * 100, 2) AS 复购率
  FROM (
    SELECT member_id, COUNT(DISTINCT order_id) AS order_cnt
    FROM orders WHERE member_id IS NOT NULL AND order_date BETWEEN [起始] AND [结束]
    GROUP BY member_id
  ) t
  ```

## 指标 4：客单价

- **定义**：统计周期内净销售额 / 有消费的去重会员数（或去重订单数）
- **按会员口径**：`SUM(order_amount) / COUNT(DISTINCT member_id)`
- **按订单口径**：`SUM(order_amount) / COUNT(DISTINCT order_id)`
- **数据来源**：orders 表
- **注意**：member_id 可能为 NULL（非会员消费），计算会员客单价时需加 `WHERE member_id IS NOT NULL`

## 指标 5：会员等级分布

- **定义**：各等级会员的数量及占比
- **等级映射**：1=标准卡, 2=银卡, 3=金卡, 4=钻卡
- **数据来源**：members 表
- **示例 SQL**：`SELECT member_level, COUNT(*) AS 人数 FROM members GROUP BY member_level ORDER BY member_level`

## 指标 6：品类销售占比

- **定义**：各品类净销售额占总净销售额的比例
- **计算公式**：`品类净销售额 / 总净销售额 × 100%`
- **数据来源**：orders 表（category 字段）
- **示例 SQL**：
  ```sql
  SELECT category AS 品类, SUM(order_amount) AS 净销售额,
    ROUND(SUM(order_amount) / (SELECT SUM(order_amount) FROM orders WHERE order_date BETWEEN [起始] AND [结束]) * 100, 2) AS 销售占比
  FROM orders WHERE order_date BETWEEN [起始] AND [结束]
  GROUP BY category ORDER BY 净销售额 DESC
  ```

## 指标 7：门店销售排名

- **定义**：各门店净销售额排名
- **数据来源**：orders 表 JOIN stores 表（orders.store_id = stores.store_id）
- **示例 SQL**：
  ```sql
  SELECT s.store_name AS 门店, SUM(o.order_amount) AS 净销售额
  FROM orders o JOIN stores s ON o.store_id = s.store_id
  WHERE o.order_date BETWEEN [起始] AND [结束]
  GROUP BY s.store_id, s.store_name ORDER BY 净销售额 DESC LIMIT 20
  ```

## 指标 8：大区/办事处销售对比

- **定义**：各大区或办事处的净销售额对比
- **数据来源**：orders 表 JOIN stores 表
- **大区维度**：`GROUP BY s.region`
- **办事处维度**：`GROUP BY s.region, s.office`

## 指标 9：优惠券核销率

- **定义**：已消费（核销）的优惠券数占总发放优惠券数的比例
- **计算公式**：`已消费券数 / 总发放券数 × 100%`
- **数据来源**：coupons 表
- **判断已消费**：`status = '已消费'` 或 `use_date IS NOT NULL`
- **示例 SQL**：
  ```sql
  SELECT 
    COUNT(*) AS 发放总数,
    SUM(CASE WHEN status='已消费' THEN 1 ELSE 0 END) AS 已核销数,
    ROUND(SUM(CASE WHEN status='已消费' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS 核销率
  FROM coupons
  ```

## 指标 10：会员流失率

- **定义**：统计周期内有消费但下一个周期未再消费的会员占比
- **简化口径（近90天未消费视为流失）**：`最后消费日期距今超过90天的会员数 / 总会员数`
- **数据来源**：members 表（last_consume_date 字段）
- **注意**：当前数据为8月单月，流失分析需结合更长时间范围数据

## 指标 11：券类型分析

- **定义**：按优惠券名称/类型分类的发放、核销、带动销售情况
- **券类型识别**：通过 coupon_name 关键词判断
  - 含"生日" → 生日券
  - 含"贵宾" → 贵宾券
  - 含"盲盒" → 盲盒券
  - 含"好友" → 好友卡
  - 其他 → 其他券
- **带动销售**：已消费券的 order_amount 之和
- **示例 SQL**：
  ```sql
  SELECT 
    CASE 
      WHEN coupon_name LIKE '%生日%' THEN '生日券'
      WHEN coupon_name LIKE '%贵宾%' THEN '贵宾券'
      WHEN coupon_name LIKE '%盲盒%' THEN '盲盒券'
      WHEN coupon_name LIKE '%好友%' THEN '好友卡'
      ELSE '其他券'
    END AS 券类型,
    COUNT(*) AS 发放数,
    SUM(CASE WHEN status='已消费' THEN 1 ELSE 0 END) AS 核销数,
    ROUND(SUM(CASE WHEN status='已消费' THEN order_amount ELSE 0 END), 2) AS 带动销售额
  FROM coupons GROUP BY 券类型 ORDER BY 发放数 DESC
  ```

## 指标 12：注册渠道分析

- **定义**：各注册渠道的会员数量及质量
- **数据来源**：members 表（register_channel 字段）
- **可分析维度**：新增会员数、各渠道会员的消费转化率、客单价

## 指标 13：企微好友分析

- **定义**：企微好友与非企微好友的消费对比
- **数据来源**：members 表（is_wecom_friend 字段，1=是, 0=否）JOIN orders 表
- **分析维度**：企微好友的消费率、客单价、复购率对比

## 指标 14：折扣分析

- **定义**：各折扣类型的销售占比
- **数据来源**：orders 表（discount 字段，如：原价、7折等）
- **分析维度**：各折扣的订单数、净销售额、占比

## 指标 15：退货率

- **定义**：退货订单数（或金额）占总销售订单数（或金额）的比例
- **按订单数**：`退货订单数 / 销售订单数 × 100%`（注意用 DISTINCT order_id）
- **按金额**：`ABS(退货金额) / 销售金额 × 100%`
- **数据来源**：orders 表（data_type 字段）
- **注意**：退货金额为负数，计算比例时取绝对值
