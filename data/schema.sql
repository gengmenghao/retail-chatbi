-- =============================================
-- ChatBI 零售会员数据库 Schema
-- 数据库：chatbi
-- =============================================

CREATE DATABASE IF NOT EXISTS chatbi DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE chatbi;

-- 1. 会员表
CREATE TABLE IF NOT EXISTS members (
    member_id        BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '会员ID',
    name             VARCHAR(50)    NOT NULL COMMENT '会员姓名',
    phone            VARCHAR(20)    NOT NULL COMMENT '手机号',
    gender           TINYINT        DEFAULT 0 COMMENT '性别 0未知 1男 2女',
    member_level     TINYINT        NOT NULL DEFAULT 1 COMMENT '会员等级 1普通 2银卡 3金卡 4黑金',
    register_date    DATE           NOT NULL COMMENT '注册日期',
    register_store   VARCHAR(50)    DEFAULT NULL COMMENT '注册门店',
    total_consumption DECIMAL(12,2) DEFAULT 0 COMMENT '累计消费金额',
    last_consume_date DATE          DEFAULT NULL COMMENT '最近消费日期',
    is_active        TINYINT        DEFAULT 1 COMMENT '是否活跃 1活跃 0流失',
    created_at       DATETIME       DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
) COMMENT='会员信息表';

-- 2. 商品表
CREATE TABLE IF NOT EXISTS products (
    product_id      BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '商品ID',
    product_name    VARCHAR(100)   NOT NULL COMMENT '商品名称',
    category        VARCHAR(50)    NOT NULL COMMENT '品类：西服/衬衫/夹克/裤装/大衣/配饰等',
    price           DECIMAL(10,2)  NOT NULL COMMENT '零售价',
    cost            DECIMAL(10,2)  NOT NULL COMMENT '成本价',
    is_customized   TINYINT        DEFAULT 0 COMMENT '是否定制款 1是 0否',
    stock           INT            DEFAULT 0 COMMENT '库存',
    sale_status     TINYINT        DEFAULT 1 COMMENT '销售状态 1在售 0停售'
) COMMENT='商品表';

-- 3. 订单表
CREATE TABLE IF NOT EXISTS orders (
    order_id        BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '订单ID',
    order_no        VARCHAR(32)    NOT NULL COMMENT '订单号',
    member_id       BIGINT         NOT NULL COMMENT '会员ID',
    product_id      BIGINT         NOT NULL COMMENT '商品ID',
    store_id        VARCHAR(20)    DEFAULT NULL COMMENT '门店编码',
    order_amount    DECIMAL(10,2)  NOT NULL COMMENT '订单金额',
    order_qty       INT            DEFAULT 1 COMMENT '购买数量',
    order_date      DATE           NOT NULL COMMENT '下单日期',
    pay_status      TINYINT        DEFAULT 1 COMMENT '支付状态 1已支付 0未支付',
    order_source    VARCHAR(20)    DEFAULT '门店' COMMENT '订单来源：门店/小程序/直播/导购企微',
    created_at      DATETIME       DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_member (member_id),
    INDEX idx_date (order_date),
    INDEX idx_store (store_id)
) COMMENT='订单表';

-- 4. 优惠券表
CREATE TABLE IF NOT EXISTS coupons (
    coupon_id       BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '券ID',
    coupon_type     VARCHAR(20)    NOT NULL COMMENT '券类型：生日券/贵宾券/新人券/复购券',
    coupon_name     VARCHAR(50)    NOT NULL COMMENT '券名称',
    face_value      DECIMAL(10,2)  NOT NULL COMMENT '面额',
    member_id       BIGINT         NOT NULL COMMENT '领券会员ID',
    issue_date      DATE           NOT NULL COMMENT '发放日期',
    expire_date     DATE           NOT NULL COMMENT '过期日期',
    use_date        DATE           DEFAULT NULL COMMENT '核销日期',
    status          TINYINT        DEFAULT 0 COMMENT '状态 0未使用 1已核销 2已过期',
    order_id        BIGINT         DEFAULT NULL COMMENT '核销关联订单ID',
    INDEX idx_member (member_id),
    INDEX idx_type (coupon_type),
    INDEX idx_status (status)
) COMMENT='优惠券表';

-- 5. 会员标签表
CREATE TABLE IF NOT EXISTS member_tags (
    id              BIGINT PRIMARY KEY AUTO_INCREMENT,
    member_id       BIGINT         NOT NULL COMMENT '会员ID',
    tag_name        VARCHAR(50)    NOT NULL COMMENT '标签：高价值/定制会员/沉睡会员/新客/高频会员',
    tag_value       VARCHAR(100)   DEFAULT NULL COMMENT '标签值',
    customized_ratio DECIMAL(5,2)  DEFAULT 0 COMMENT '定制消费占比%',
    update_date     DATE           DEFAULT NULL COMMENT '更新时间',
    INDEX idx_member (member_id),
    INDEX idx_tag (tag_name)
) COMMENT='会员标签表';

-- 6. 门店表
CREATE TABLE IF NOT EXISTS stores (
    store_id        VARCHAR(20) PRIMARY KEY COMMENT '门店编码',
    store_name      VARCHAR(100)   NOT NULL COMMENT '门店名称',
    region          VARCHAR(50)    DEFAULT NULL COMMENT '大区：华北/华东/华南/西南等',
    city            VARCHAR(50)    DEFAULT NULL COMMENT '城市',
    open_date       DATE           DEFAULT NULL COMMENT '开业日期',
    is_blindbox     TINYINT        DEFAULT 0 COMMENT '是否盲盒机门店 1是 0否'
) COMMENT='门店表';
