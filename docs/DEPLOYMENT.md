# 部署指南

本文档详细描述零售 ChatBI 的各种部署方式，包括本地部署、Docker 部署、云服务器部署和内网穿透演示。

## 目录

- [1. 本地部署](#1-本地部署)
- [2. Docker 部署](#2-docker-部署)
- [3. 云服务器部署](#3-云服务器部署)
- [4. 内网穿透（快速演示）](#4-内网穿透快速演示)
- [5. Nginx 反向代理配置](#5-nginx-反向代理配置)
- [6. 系统服务配置（systemd）](#6-系统服务配置systemd)
- [7. 生产环境检查清单](#7-生产环境检查清单)

---

## 1. 本地部署

### 1.1 环境要求

- Python ≥ 3.10
- MySQL ≥ 8.0
- 操作系统：Windows / macOS / Linux

### 1.2 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/your-username/chatbi.git
cd chatbi

# 2. 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 MySQL 和 LLM 配置

# 5. 初始化数据库
mysql -u root -p < data/schema.sql

# 6. （可选）生成模拟数据
python data/seed_data.py

# 7. 启动服务
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 1.3 验证部署

```bash
# 健康检查
curl http://127.0.0.1:8000/api/health
# 预期输出：{"status":"ok","service":"chatbi"}

# 浏览器访问
# http://127.0.0.1:8000
```

---

## 2. Docker 部署

### 2.1 前置要求

- Docker ≥ 20.10
- Docker Compose ≥ 2.0

### 2.2 使用 Docker Compose（推荐）

项目根目录提供了 `docker-compose.yml`，一键启动 MySQL + ChatBI：

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，注意：
# - DB_HOST=mysql（使用 docker-compose 中的服务名）
# - LLM_API_KEY 填入你的 key

# 2. 构建并启动
docker-compose up -d

# 3. 查看日志
docker-compose logs -f chatbi

# 4. 停止服务
docker-compose down

# 5. 停止并删除数据卷（谨慎）
docker-compose down -v
```

### 2.3 仅 Docker 运行 ChatBI（使用外部 MySQL）

```bash
# 构建镜像
docker build -t chatbi:latest .

# 运行容器（连接外部 MySQL）
docker run -d \
  --name chatbi \
  -p 8000:8000 \
  -e DB_HOST=host.docker.internal \
  -e DB_PORT=3306 \
  -e DB_USER=root \
  -e DB_PASSWORD=your_password \
  -e DB_NAME=chatbi \
  -e LLM_BASE_URL=https://api.deepseek.com \
  -e LLM_API_KEY=sk-your-key \
  -e LLM_MODEL=deepseek-chat \
  -e AUTH_ENABLED=true \
  -e AUTH_USER=admin \
  -e AUTH_PASSWORD=your_password \
  chatbi:latest
```

### 2.4 Dockerfile 说明

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 3. 云服务器部署

### 3.1 服务器选型

| 配置 | 适用场景 | 参考价格（月） |
|------|----------|----------------|
| 2核2G | 演示/小流量 | ¥40-60 |
| 2核4G | 中小团队使用 | ¥60-100 |
| 4核8G | 生产环境 | ¥150-250 |

推荐：阿里云轻量应用服务器 / 腾讯云轻量应用服务器，新用户常有优惠。

### 3.2 系统初始化

```bash
# 以 Ubuntu 22.04 为例

# 1. 更新系统
sudo apt update && sudo apt upgrade -y

# 2. 安装 Python 3.11
sudo apt install -y python3.11 python3.11-venv python3-pip

# 3. 安装 MySQL 8.0
sudo apt install -y mysql-server
sudo systemctl start mysql
sudo systemctl enable mysql

# 4. 配置 MySQL
sudo mysql_secure_installation
sudo mysql -u root -p
```

```sql
-- 创建数据库和用户
CREATE DATABASE chatbi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'chatbi'@'localhost' IDENTIFIED BY 'your_strong_password';
GRANT SELECT ON chatbi.* TO 'chatbi'@'localhost';  -- 只读权限
FLUSH PRIVILEGES;
EXIT;
```

> **安全建议**：生产环境使用只读数据库账号，即使应用层安全校验被绕过也无法修改数据。

### 3.3 部署应用

```bash
# 1. 创建应用目录
sudo mkdir -p /opt/chatbi
sudo chown $USER:$USER /opt/chatbi
cd /opt/chatbi

# 2. 克隆代码
git clone https://github.com/your-username/chatbi.git .

# 3. 创建虚拟环境
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
vim .env  # 填入生产配置

# 5. 初始化数据库
mysql -u root -p chatbi < data/schema.sql

# 6. 导入数据（根据实际情况）
# python scripts/import_real_data.py

# 7. 测试启动
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 3.4 配置防火墙

```bash
# Ubuntu UFW
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable

# 阿里云/腾讯云还需要在控制台安全组中开放对应端口
```

> **注意**：不要直接开放 8000 端口到公网，应该通过 Nginx 反向代理（见 [第5节](#5-nginx-反向代理配置)）。

---

## 4. 内网穿透（快速演示）

内网穿透适合面试演示、临时分享，不需要购买服务器和域名。

### 4.1 cpolar（推荐，国内访问快）

```bash
# 1. 下载安装 cpolar
# Windows: https://www.cpolar.com/download
# Linux: curl -L https://www.cpolar.com/static/downloads/install-release-cpolar.sh | sudo bash

# 2. 注册账号并配置 authtoken
cpolar authtoken your_authtoken

# 3. 启动 ChatBI
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4. 新开终端，启动内网穿透
cpolar http 8000

# 5. 查看公网地址
# 终端会显示类似：https://xxxx.r34.cpolar.top
# 或访问 http://127.0.0.4044 查看管理界面
```

**免费版限制**：
- URL 随机，重启后变化
- 带宽 1MB/s
- 每次只能开 1 个隧道

**付费版（¥99/年起）**：
- 固定子域名
- 更大带宽
- 更多隧道

### 4.2 ngrok（国际通用）

```bash
# 1. 安装 ngrok
# https://ngrok.com/download

# 2. 配置 authtoken
ngrok config add-authtoken your_token

# 3. 启动穿透
ngrok http 8000
```

### 4.3 演示注意事项

1. **本地电脑必须开机**：内网穿透依赖本地服务运行
2. **网络稳定**：建议使用有线网络或稳定的 WiFi
3. **提前测试**：面试前 10 分钟启动并测试公网地址可访问
4. **准备备用方案**：如果内网穿透不稳定，提前准备好录屏或截图作为备用

---

## 5. Nginx 反向代理配置

### 5.1 安装 Nginx

```bash
sudo apt install -y nginx
```

### 5.2 配置反向代理

```bash
sudo vim /etc/nginx/sites-available/chatbi
```

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 替换为你的域名

    # 客户端最大上传大小
    client_max_body_size 10M;

    # Gzip 压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1024;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持（如需要）
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # 超时设置（LLM 调用可能较慢）
        proxy_read_timeout 120s;
        proxy_connect_timeout 10s;
        proxy_send_timeout 120s;

        # 缓冲设置
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
    }

    # 静态文件缓存（如果 Nginx 直接服务静态文件）
    location /static/ {
        proxy_pass http://127.0.0.1:8000/static/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}
```

### 5.3 启用配置

```bash
sudo ln -s /etc/nginx/sites-available/chatbi /etc/nginx/sites-enabled/
sudo nginx -t  # 测试配置
sudo systemctl reload nginx
```

### 5.4 配置 HTTPS（推荐）

使用 Let's Encrypt 免费证书：

```bash
# 安装 Certbot
sudo apt install -y certbot python3-certbot-nginx

# 自动获取并配置证书
sudo certbot --nginx -d your-domain.com

# 证书自动续期（Certbot 会自动配置定时任务）
sudo certbot renew --dry-run  # 测试续期
```

---

## 6. 系统服务配置（systemd）

将 ChatBI 配置为系统服务，开机自启、崩溃自动重启。

### 6.1 创建服务文件

```bash
sudo vim /etc/systemd/system/chatbi.service
```

```ini
[Unit]
Description=Retail ChatBI Agent
After=network.target mysql.service
Wants=mysql.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/chatbi
Environment="PATH=/opt/chatbi/.venv/bin"
ExecStart=/opt/chatbi/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2

# 重启策略
Restart=always
RestartSec=5

# 资源限制
LimitNOFILE=65536
MemoryMax=2G

# 日志
StandardOutput=journal
StandardError=journal
SyslogIdentifier=chatbi

[Install]
WantedBy=multi-user.target
```

### 6.2 启动服务

```bash
sudo systemctl daemon-reload
sudo systemctl start chatbi
sudo systemctl enable chatbi  # 开机自启

# 查看状态
sudo systemctl status chatbi

# 查看日志
sudo journalctl -u chatbi -f  # 实时日志
sudo journalctl -u chatbi --since "1 hour ago"  # 最近1小时日志
```

### 6.3 多 Worker 配置

对于生产环境，建议使用多 Worker 提升并发能力：

```bash
# 查看 CPU 核心数
nproc

# Worker 数量建议：CPU 核心数 * 2 + 1
# 修改 service 文件中的 ExecStart
ExecStart=/opt/chatbi/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 5
```

> **注意**：多 Worker 模式下，每个 Worker 会独立加载模型和建立数据库连接，内存占用会相应增加。

---

## 7. 生产环境检查清单

部署到生产环境前，请逐项检查：

### 7.1 安全检查

- [ ] **数据库账号**：使用只读账号，而非 root
- [ ] **API Key**：存储在环境变量或密钥管理服务，不硬编码在代码中
- [ ] **访问认证**：`AUTH_ENABLED=true`，设置强密码
- [ ] **HTTPS**：配置 SSL 证书，不使用明文 HTTP
- [ ] **防火墙**：只开放 80/443 端口，不直接暴露 8000
- [ ] **SQL 安全**：确认安全校验生效（测试 DROP/DELETE 是否被拦截）
- [ ] **敏感数据**：生产数据已脱敏，不包含真实个人隐私信息

### 7.2 性能检查

- [ ] **数据库索引**：确认常用查询字段已建索引
- [ ] **连接池**：数据库连接池配置合理
- [ ] **Worker 数量**：根据 CPU 核心数配置合适的 Worker 数
- [ ] **超时设置**：LLM 调用和 SQL 执行的超时时间合理
- [ ] **监控告警**：配置服务健康检查和异常告警

### 7.3 可维护性检查

- [ ] **日志**：配置日志轮转，避免磁盘占满
- [ ] **备份**：数据库定期备份
- [ ] **版本管理**：使用 Git tag 标记生产版本
- [ ] **回滚方案**：准备好快速回滚到上一版本的方案
- [ ] **文档**：部署文档、运维手册、应急处理流程齐全

### 7.4 合规检查

- [ ] **数据合规**：确认数据使用符合公司数据安全政策和相关法规
- [ ] **用户协议**：如果面向外部用户，准备好用户协议和隐私政策
- [ ] **LLM 使用合规**：确认使用的 LLM 服务符合数据出境等合规要求

---

## 8. 故障排查

### 8.1 服务启动失败

```bash
# 查看详细错误日志
sudo journalctl -u chatbi -n 100 --no-pager

# 常见原因：
# 1. 端口被占用：sudo lsof -i :8000
# 2. 数据库连接失败：检查 .env 中的数据库配置
# 3. 依赖缺失：重新 pip install -r requirements.txt
# 4. 权限不足：检查 WorkingDirectory 和文件权限
```

### 8.2 LLM 调用失败

```bash
# 检查 API Key 是否正确
echo $LLM_API_KEY

# 检查网络连通性
curl -I https://api.deepseek.com

# 检查 API 额度是否用完
# 登录 LLM 服务商控制台查看用量
```

### 8.3 SQL 执行慢

```sql
-- 查看慢查询
SHOW VARIABLES LIKE 'slow_query_log';
SHOW VARIABLES LIKE 'long_query_time';

-- 分析查询执行计划
EXPLAIN SELECT ...;

-- 检查索引
SHOW INDEX FROM table_name;
```

### 8.4 内存占用高

```bash
# 查看进程内存占用
ps aux --sort=-%mem | head -10

# 常见原因：
# 1. ChromaDB 加载大模型到内存：正常现象，约 500MB
# 2. 数据库连接池过大：调整连接数
# 3. 查询结果过大：确认 MAX_ROWS 限制生效
```

---

## 9. 监控与告警

### 9.1 健康检查

系统提供 `/api/health` 接口，可接入各种监控系统：

```bash
# 简单的健康检查脚本
curl -f http://127.0.0.1:8000/api/health || echo "ChatBI is down"
```

### 9.2 接入 Prometheus + Grafana（可选）

可通过 `prometheus-fastapi-instrumentator` 中间件暴露 metrics：

```bash
pip install prometheus-fastapi-instrumentator
```

```python
# 在 main.py 中添加
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)
```

然后访问 `/metrics` 查看 Prometheus 格式的指标。

---

## 10. 升级与维护

### 10.1 版本升级

```bash
cd /opt/chatbi
git pull
source .venv/bin/activate
pip install -r requirements.txt  # 安装新增依赖

# 数据库迁移（如有 schema 变更）
# mysql -u root -p chatbi < migrations/xxx.sql

sudo systemctl restart chatbi
```

### 10.2 知识库更新

```bash
# 编辑指标文档
vim docs/metrics.md

# 重新加载知识库（无需重启服务）
curl -X POST http://127.0.0.1:8000/api/reload_kb
```

### 10.3 日志轮转

配置 logrotate 防止日志占满磁盘：

```bash
sudo vim /etc/logrotate.d/chatbi
```

```
/var/log/chatbi/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0640 www-data www-data
}
```

---

部署过程中遇到问题，请参考 [FAQ.md](FAQ.md) 或提交 Issue。
