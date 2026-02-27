# 使用官方 Playwright 基础镜像（已包含 Chromium）
FROM mcr.microsoft.com/playwright/python:v1.51.0-noble

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # 配置目录（用于持久化 cookies 和输出）
    CONFIG_DIR=/app/config \
    # 默认无头模式
    HEADLESS=true

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir pymysql

# 复制应用代码
COPY main.py .
COPY src/ ./src/

# 创建配置目录（包含 output 子目录）
RUN mkdir -p /app/config/output /app/config/log

# 默认命令（常驻服务模式）
CMD ["python", "main.py", "--daemon"]


