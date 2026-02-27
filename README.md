# fasaxi-creepbug

一个用于爬取 javdb.com 月榜排行标题的 Python 爬虫工具。

## 功能特性

- 🕷️ 爬取 javdb.com 月榜排行数据
- 🔐 支持自动登录（需配置账号密码）
- 📊 支持 JSON 和 CSV 两种输出格式
- ⚡ 内置请求延时，避免被封禁
- 🔧 可配置的请求头和代理设置

## 安装

### 环境要求

- Python 3.8+

### 安装依赖

```bash
pip install -r requirements.txt

# 安装 Playwright 浏览器（首次使用浏览器模式时需要）
playwright install chromium
```

## 使用方法

### 基本用法

```bash
# 默认爬取月榜，输出为 JSON 格式
python main.py
```

### 命令行参数

```bash
# 使用浏览器模式（推荐，可绕过反爬虫）
python main.py --browser

# 只输出番号列表（纯文本，每行一个番号）
python main.py --browser --format codes

# 显示浏览器窗口（调试用）
python main.py --browser --show-browser

# 指定输出格式为 CSV
python main.py --browser --format csv

# 自定义输出目录
python main.py --output ./my_data

# 禁用自动登录（以游客身份访问）
python main.py --no-login

# 查看帮助
python main.py --help
```

> **💡 重要提示**：如果遇到 403 Forbidden 错误，请使用 `--browser` 参数启用浏览器模式。

### 登录配置

如果网站需要登录才能访问，请创建 `.env` 文件并配置账号密码：

```bash
# .env 文件内容
JAVDB_USERNAME=your_username
JAVDB_PASSWORD=your_password
```

程序会自动读取 `.env` 文件并在启动时登录。

### 输出示例

JSON 格式 (`output/rankings.json`):

```json
{
  "crawl_time": "2026-02-05 23:00:00",
  "source": "https://javdb.com/rankings/movies?p=monthly&t=censored",
  "total_count": 100,
  "titles": [
    {
      "rank": 1,
      "title": "示例标题1",
      "code": "ABC-123"
    },
    ...
  ]
}
```

## 项目结构

```
fasaxi-creepbug/
├── README.md                 # 项目说明文档
├── .env                      # 环境变量配置（需自行创建）
├── .gitignore                # Git 忽略规则
├── requirements.txt          # Python 依赖
├── src/
│   ├── __init__.py
│   ├── config.py             # 配置管理
│   ├── auth.py               # 认证模块
│   ├── scraper.py            # 核心爬虫逻辑
│   ├── parser.py             # HTML 解析模块
│   └── storage.py            # 数据存储模块
├── main.py                   # 程序入口
└── output/                   # 数据输出目录
```

## 配置说明

可以通过修改 `src/config.py` 来自定义配置：

- `REQUEST_DELAY`: 请求间隔时间（秒）
- `USER_AGENT`: 自定义 User-Agent
- `COOKIES`: 如需登录，可在此设置 Cookie
- `PROXY`: 代理服务器设置

## 注意事项

⚠️ 请遵守网站的 robots.txt 规则和服务条款。

⚠️ 本工具仅供学习和研究使用，请勿用于商业用途。

## License

MIT License
