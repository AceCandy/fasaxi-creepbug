#!/usr/bin/env python3
"""
fasaxi-creepbug - javdb.com 月榜排行爬虫

用于爬取 javdb.com 排行榜的标题信息
"""

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.scraper import Scraper
from src.parser import Parser
from src.storage import Storage
from src.config import OUTPUT_DIR, OUTPUT_FORMATS, DEFAULT_OUTPUT_FORMAT, CONFIG_DIR


def setup_logging(verbose: bool = False) -> None:
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    # 创建日志目录
    log_dir = CONFIG_DIR / "log"
    log_dir.mkdir(parents=True, exist_ok=True)

    # 按天命名日志文件
    log_file = log_dir / f"{datetime.now().strftime('%Y%m%d')}.log"

    # 配置根日志器
    logging.basicConfig(
        level=level,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(),  # 控制台输出
            logging.FileHandler(log_file, encoding="utf-8"),  # 文件输出
        ],
    )



def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        prog="fasaxi-creepbug",
        description="爬取 javdb.com 月榜排行标题",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py                    # 默认爬取月榜，输出 JSON
  python main.py --format csv       # 输出 CSV 格式
  python main.py --output ./data    # 自定义输出目录
  python main.py -v                 # 显示详细日志
        """,
    )

    parser.add_argument(
        "-f", "--format",
        choices=OUTPUT_FORMATS,
        default=DEFAULT_OUTPUT_FORMAT,
        help=f"输出格式 (默认: {DEFAULT_OUTPUT_FORMAT})",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=OUTPUT_DIR,
        help=f"输出目录 (默认: {OUTPUT_DIR})",
    )

    parser.add_argument(
        "-p", "--period",
        choices=["daily", "weekly", "monthly"],
        default="monthly",
        help="排行周期 (默认: monthly)",
    )

    parser.add_argument(
        "-t", "--type",
        choices=["censored", "uncensored"],
        default="censored",
        dest="category",
        help="分类类型 (默认: censored)",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细日志",
    )

    parser.add_argument(
        "--no-login",
        action="store_true",
        help="禁用自动登录（以游客身份访问）",
    )

    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="禁用浏览器模式（使用普通请求，极易被拦截）",
    )

    parser.add_argument(
        "--show-browser",
        action="store_true",
        help="显示浏览器窗口",
    )

    parser.add_argument(
        "--daemon",
        action="store_true",
        help="常驻服务模式，定时执行",
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=int(os.getenv("CRAWL_INTERVAL", "6")),
        help="执行间隔（小时），默认 6 小时",
    )

    return parser.parse_args()


def run_crawl(args, logger) -> int:
    """执行一次爬取任务"""
    logger.info("=" * 50)
    logger.info("fasaxi-creepbug 爬虫启动")
    logger.info("=" * 50)

    try:
        # 前置检查：检查数据库和数据状态
        logger.info("📋 正在检查数据库状态...")
        from src.database import check_should_crawl
        should_crawl, message = check_should_crawl()
        
        if not should_crawl:
            logger.warning(f"⏹️ 停止执行: {message}")
            return 0
        
        logger.info(f"✅ {message}")

        # 使用浏览器模式作为默认
        use_browser = not args.no_browser
        
        if use_browser:
            # 浏览器模式
            logger.info("🌐 使用浏览器模式（推荐）")
            from src.browser_scraper import scrape_with_browser


            rankings = scrape_with_browser(
                period=args.period,
                category=args.category,
                headless=not args.show_browser,
            )

            if not rankings:
                logger.error("获取页面失败，请检查网络连接或登录凭证")
                return 1

        else:
            # 普通 HTTP 请求模式
            logger.info("📡 使用 HTTP 请求模式")
            with Scraper(auto_login=not args.no_login) as scraper:
                logger.info(f"正在爬取 {args.period} 排行榜 ({args.category})...")

                # 获取页面内容
                html = scraper.fetch_rankings(
                    period=args.period,
                    category=args.category,
                )

                if not html:
                    logger.error("获取页面失败，请检查网络连接或代理设置")
                    logger.info("💡 提示：如果遇到 403 错误，请尝试使用 --browser 参数")
                    return 1

                # 解析数据
                logger.info("正在解析页面...")
                parser = Parser(html)
                rankings = parser.parse_rankings()

        # 检查解析结果
        if not rankings:
            logger.warning("未能解析到任何排行数据")
            logger.info("可能原因:")
            logger.info("  1. 网站结构已变更，需要更新解析器")
            logger.info("  2. 需要登录才能访问内容")
            logger.info("  3. 页面被反爬虫机制拦截")
            return 1

        logger.info(f"成功解析 {len(rankings)} 条排行数据")

        # 保存数据到本地文件
        storage = Storage(args.output)
        output_file = storage.save(rankings, format=args.format)

        logger.info("=" * 50)
        logger.info(f"✅ 爬取完成!")
        logger.info(f"📊 共 {len(rankings)} 条数据")
        logger.info(f"📁 输出文件: {output_file}")
        logger.info("=" * 50)

        # 预览前 5 条数据
        logger.info("\n📋 数据预览 (前 5 条):")
        for item in rankings[:5]:
            logger.info(f"  #{item['rank']:02d} [{item['code']}] {item['title'][:50]}...")

        # 保存数据到数据库
        logger.info("\n📤 正在保存到数据库...")
        from src.database import save_to_database
        if save_to_database(rankings):
            logger.info("✅ 数据库写入成功")
        else:
            logger.warning("⚠️ 数据库写入失败或数据已存在")

        return 0


    except KeyboardInterrupt:
        logger.info("\n用户中断，退出程序")
        return 130

    except Exception as e:
        logger.exception(f"程序运行出错: {e}")
        return 1


def main() -> int:
    """主函数"""
    args = parse_args()
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    if args.daemon:
        # 常驻服务模式
        interval_seconds = args.interval * 3600
        logger.info(f"🔄 启动常驻服务模式，执行间隔: {args.interval} 小时")
        
        while True:
            try:
                run_crawl(args, logger)
            except Exception as e:
                logger.exception(f"执行任务时出错: {e}")
            
            logger.info(f"💤 等待 {args.interval} 小时后执行下一次...")
            time.sleep(interval_seconds)
    else:
        # 单次执行模式
        return run_crawl(args, logger)


if __name__ == "__main__":
    sys.exit(main() or 0)
