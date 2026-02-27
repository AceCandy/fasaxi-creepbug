"""
数据库操作模块

负责将爬取的数据存储到 MySQL 数据库
"""

import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Any, Optional

import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)

# 从环境变量读取数据库配置
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "embyboss"),
    "charset": "utf8mb4",
}

# 表名和类型
TABLE_NAME = "jav_rank"
RANK_TYPE = "JavDB有码-月榜"



class DatabaseManager:
    """数据库管理器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化数据库管理器

        Args:
            config: 数据库配置，如不提供则使用默认配置
        """
        self.config = config or DB_CONFIG
        self.connection = None

    def connect(self) -> bool:
        """
        连接数据库

        Returns:
            连接是否成功
        """
        try:
            self.connection = pymysql.connect(
                host=self.config["host"],
                port=self.config["port"],
                user=self.config["user"],
                password=self.config["password"],
                database=self.config["database"],
                charset=self.config["charset"],
                cursorclass=DictCursor,
            )
            logger.info(f"✅ 成功连接到数据库: {self.config['host']}:{self.config['port']}")
            return True
        except pymysql.Error as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False

    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.debug("数据库连接已关闭")

    def check_table_exists(self) -> bool:
        """
        检查目标表是否存在

        Returns:
            表是否存在
        """
        if not self.connection:
            logger.error("未连接到数据库")
            return False

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT COUNT(*) as cnt FROM information_schema.tables "
                    "WHERE table_schema = %s AND table_name = %s",
                    (self.config["database"], TABLE_NAME),
                )
                result = cursor.fetchone()
                exists = result["cnt"] > 0
                if exists:
                    logger.info(f"✅ 表 `{TABLE_NAME}` 存在")
                else:
                    logger.error(f"❌ 表 `{TABLE_NAME}` 不存在，请先创建表")
                return exists
        except pymysql.Error as e:
            logger.error(f"检查表存在性时出错: {e}")
            return False

    def check_data_exists(self, rank_date: str) -> bool:
        """
        检查当天数据是否已存在

        Args:
            rank_date: 日期字符串，格式 YYYYMMDD

        Returns:
            数据是否已存在
        """
        if not self.connection:
            logger.error("未连接到数据库")
            return False

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    f"SELECT COUNT(*) as cnt FROM `{TABLE_NAME}` "
                    "WHERE rank_type = %s AND rank_date = %s",
                    (RANK_TYPE, rank_date),
                )
                result = cursor.fetchone()
                exists = result["cnt"] > 0
                if exists:
                    logger.warning(f"⚠️ 数据已存在: rank_type={RANK_TYPE}, rank_date={rank_date}")
                return exists
        except pymysql.Error as e:
            logger.error(f"检查数据存在性时出错: {e}")
            return False

    def insert_ranking_data(self, rank_date: str, codes: List[str]) -> bool:
        """
        插入排行榜数据

        Args:
            rank_date: 日期字符串，格式 YYYYMMDD
            codes: 番号列表

        Returns:
            插入是否成功
        """
        if not self.connection:
            logger.error("未连接到数据库")
            return False

        try:
            with self.connection.cursor() as cursor:
                ser_list_json = json.dumps(codes, ensure_ascii=False)
                cursor.execute(
                    f"INSERT INTO `{TABLE_NAME}` (rank_type, rank_date, ser_list) "
                    "VALUES (%s, %s, %s)",
                    (RANK_TYPE, rank_date, ser_list_json),
                )
            self.connection.commit()
            logger.info(f"✅ 成功插入数据: rank_type={RANK_TYPE}, rank_date={rank_date}, 共 {len(codes)} 条")
            return True
        except pymysql.Error as e:
            logger.error(f"插入数据时出错: {e}")
            self.connection.rollback()
            return False

    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        return False


def save_to_database(rankings: List[Dict[str, Any]]) -> bool:
    """
    将排行榜数据保存到数据库

    Args:
        rankings: 排行榜数据列表

    Returns:
        保存是否成功
    """
    # 获取当天日期
    today = datetime.now().strftime("%Y%m%d")

    with DatabaseManager() as db:
        # 1. 检查连接
        if not db.connection:
            logger.error("无法连接到数据库，停止执行")
            return False

        # 2. 检查表是否存在
        if not db.check_table_exists():
            logger.error("目标表不存在，停止执行")
            return False

        # 3. 提取番号列表
        codes = [item["code"] for item in rankings if item.get("code")]
        if not codes:
            logger.warning("没有可保存的番号数据")
            return False

        # 4. 插入数据
        return db.insert_ranking_data(today, codes)


def check_should_crawl() -> tuple[bool, str]:
    """
    检查是否需要执行爬虫

    Returns:
        (should_crawl, message): 是否需要爬虫，以及原因说明
    """
    today = datetime.now().strftime("%Y%m%d")

    with DatabaseManager() as db:
        # 1. 检查连接
        if not db.connection:
            return False, "无法连接到数据库"

        # 2. 检查表是否存在
        if not db.check_table_exists():
            return False, f"表 `{TABLE_NAME}` 不存在"

        # 3. 检查当天数据是否已存在
        if db.check_data_exists(today):
            return False, f"当天数据已存在 (rank_date={today})"

        return True, "数据库检查通过，可以开始爬取"

