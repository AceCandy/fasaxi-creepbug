"""
配置管理模块

包含爬虫运行所需的所有配置项
"""

import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 配置目录（统一使用 config 目录）
CONFIG_DIR = Path(os.getenv("CONFIG_DIR", PROJECT_ROOT / "config"))

# 输出目录
OUTPUT_DIR = CONFIG_DIR / "output"

# Cookie 存储路径
COOKIES_FILE = CONFIG_DIR / ".cookies.json"



# 目标 URL
BASE_URL = "https://javdb.com"
RANKING_URL = f"{BASE_URL}/rankings/movies"

# 默认请求参数
DEFAULT_PARAMS = {
    "p": "monthly",  # monthly: 月榜, weekly: 周榜, daily: 日榜
    "t": "censored"  # censored: 有码, uncensored: 无码
}

# 请求延时（秒）- 避免请求过快被封禁
REQUEST_DELAY = 1.5

# 最大重试次数
MAX_RETRIES = 3

# 请求超时时间（秒）
REQUEST_TIMEOUT = 30

# 请求头 - 模拟真实浏览器
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,ja;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
    "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

# Cookie 设置（如需登录后访问，请在此填写 Cookie）
# 格式: "key1=value1; key2=value2"
COOKIES = os.environ.get("JAVDB_COOKIES", "")

# 代理设置（如需使用代理，请在此配置）
# 格式: {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
PROXY = None

# 如果设置了环境变量，使用环境变量的代理
_proxy_url = os.environ.get("HTTP_PROXY") or os.environ.get("HTTPS_PROXY")
if _proxy_url:
    PROXY = {
        "http": _proxy_url,
        "https": _proxy_url
    }

# 输出格式选项
OUTPUT_FORMATS = ["json", "csv", "codes"]
DEFAULT_OUTPUT_FORMAT = "json"
