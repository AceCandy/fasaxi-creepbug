"""
核心爬虫模块

负责发起 HTTP 请求,获取网页内容
"""

import time
import logging
from typing import Optional

import requests
from requests.exceptions import RequestException

from .config import (
    RANKING_URL,
    DEFAULT_PARAMS,
    HEADERS,
    COOKIES,
    PROXY,
    REQUEST_DELAY,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
)
from .auth import Authenticator

# 配置日志
logger = logging.getLogger(__name__)


class Scraper:
    """网页爬取器"""

    def __init__(
        self,
        delay: float = REQUEST_DELAY,
        timeout: int = REQUEST_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        auto_login: bool = True,
    ):
        """
        初始化爬取器

        Args:
            delay: 请求间隔时间（秒）
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            auto_login: 是否自动登录
        """
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        self.auto_login = auto_login
        self.session = self._create_session()
        self._last_request_time = 0.0
        self._logged_in = False

        # 如果启用自动登录，尝试登录
        if self.auto_login:
            self._perform_login()

    def _create_session(self) -> requests.Session:
        """创建请求会话"""
        session = requests.Session()
        session.headers.update(HEADERS)

        # 设置 Cookie
        if COOKIES:
            for cookie_pair in COOKIES.split(";"):
                cookie_pair = cookie_pair.strip()
                if "=" in cookie_pair:
                    key, value = cookie_pair.split("=", 1)
                    session.cookies.set(key.strip(), value.strip())

        # 设置代理
        if PROXY:
            session.proxies.update(PROXY)

        return session

    def _perform_login(self) -> None:
        """执行登录"""
        logger.info("正在尝试自动登录...")
        authenticator = Authenticator()
        success = authenticator.login(self.session)

        if success:
            self._logged_in = True
            logger.info("✅ 自动登录成功")
        else:
            logger.warning("⚠️ 自动登录失败，将以游客身份继续")

    def _wait_for_delay(self) -> None:
        """等待请求间隔"""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.delay:
            sleep_time = self.delay - elapsed
            logger.debug(f"等待 {sleep_time:.2f} 秒...")
            time.sleep(sleep_time)

    def fetch(self, url: str, params: Optional[dict] = None) -> Optional[str]:
        """
        获取网页内容

        Args:
            url: 目标 URL
            params: 请求参数

        Returns:
            网页 HTML 内容，失败返回 None
        """
        self._wait_for_delay()

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"正在请求: {url} (尝试 {attempt}/{self.max_retries})")

                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout,
                )
                self._last_request_time = time.time()

                response.raise_for_status()
                response.encoding = response.apparent_encoding or "utf-8"

                logger.info(f"请求成功，状态码: {response.status_code}")
                return response.text

            except RequestException as e:
                logger.warning(f"请求失败 ({attempt}/{self.max_retries}): {e}")
                if attempt < self.max_retries:
                    wait_time = attempt * 2  # 指数退避
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        logger.error(f"请求失败，已达最大重试次数: {url}")
        return None

    def fetch_rankings(
        self,
        period: str = "monthly",
        category: str = "censored",
    ) -> Optional[str]:
        """
        获取排行榜页面

        Args:
            period: 排行周期 (daily, weekly, monthly)
            category: 分类 (censored, uncensored)

        Returns:
            排行榜页面 HTML 内容
        """
        params = {
            "p": period,
            "t": category,
        }
        return self.fetch(RANKING_URL, params=params)

    def close(self) -> None:
        """关闭会话"""
        self.session.close()
        logger.debug("会话已关闭")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False
