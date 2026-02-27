"""
认证模块

负责处理 javdb.com 的登录认证
"""

import logging
import os
from typing import Optional

import requests
from dotenv import load_dotenv

from .config import BASE_URL, HEADERS

# 加载环境变量
load_dotenv()

# 配置日志
logger = logging.getLogger(__name__)


class Authenticator:
    """认证管理器"""

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        """
        初始化认证管理器

        Args:
            username: 用户名（如不提供则从环境变量读取）
            password: 密码（如不提供则从环境变量读取）
        """
        self.username = username or os.getenv("JAVDB_USERNAME")
        self.password = password or os.getenv("JAVDB_PASSWORD")
        self.session = None

    def login(self, session: requests.Session) -> bool:
        """
        执行登录

        Args:
            session: requests 会话对象

        Returns:
            登录是否成功
        """
        if not self.username or not self.password:
            logger.error("未提供登录凭证，请设置环境变量 JAVDB_USERNAME 和 JAVDB_PASSWORD")
            return False

        self.session = session

        try:
            # 步骤 1: 访问登录页面获取 CSRF token
            login_page_url = f"{BASE_URL}/login"
            logger.info(f"正在访问登录页面: {login_page_url}")

            response = session.get(login_page_url, timeout=30)
            response.raise_for_status()

            # 从页面中提取 CSRF token
            csrf_token = self._extract_csrf_token(response.text)
            if not csrf_token:
                logger.warning("未找到 CSRF token，尝试不使用 token 登录")

            # 步骤 2: 提交登录表单
            login_url = f"{BASE_URL}/login"
            login_data = {
                "username": self.username,
                "password": self.password,
            }

            # 如果有 CSRF token，添加到表单数据
            if csrf_token:
                login_data["authenticity_token"] = csrf_token

            logger.info(f"正在提交登录表单，用户名: {self.username}")

            response = session.post(
                login_url,
                data=login_data,
                headers={
                    **HEADERS,
                    "Referer": login_page_url,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                timeout=30,
                allow_redirects=True,
            )

            # 检查登录是否成功
            if self._is_logged_in(response):
                logger.info("✅ 登录成功！")
                return True
            else:
                logger.error("❌ 登录失败，请检查用户名和密码")
                logger.debug(f"响应状态码: {response.status_code}")
                logger.debug(f"响应 URL: {response.url}")
                return False

        except requests.RequestException as e:
            logger.error(f"登录过程中发生错误: {e}")
            return False

    def _extract_csrf_token(self, html: str) -> Optional[str]:
        """
        从 HTML 中提取 CSRF token

        Args:
            html: HTML 内容

        Returns:
            CSRF token 或 None
        """
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "lxml")

        # 尝试多种常见的 CSRF token 位置
        # 方式 1: meta 标签
        meta_token = soup.find("meta", attrs={"name": "csrf-token"})
        if meta_token and meta_token.get("content"):
            return meta_token["content"]

        # 方式 2: 隐藏的 input 字段
        input_token = soup.find("input", attrs={"name": "authenticity_token"})
        if input_token and input_token.get("value"):
            return input_token["value"]

        # 方式 3: 其他可能的名称
        for name in ["csrf_token", "_csrf", "csrf"]:
            token_input = soup.find("input", attrs={"name": name})
            if token_input and token_input.get("value"):
                return token_input["value"]

        return None

    def _is_logged_in(self, response: requests.Response) -> bool:
        """
        检查是否已登录

        Args:
            response: 登录后的响应对象

        Returns:
            是否已登录
        """
        # 检查方式 1: 检查是否被重定向到首页或用户页面
        if "/login" not in response.url:
            return True

        # 检查方式 2: 检查响应中是否包含登录失败的标志
        if "Invalid" in response.text or "incorrect" in response.text.lower():
            return False

        # 检查方式 3: 检查 Cookie 中是否有会话标识
        session_cookies = ["_jdb_session", "remember_me_token", "user_session"]
        for cookie_name in session_cookies:
            if cookie_name in self.session.cookies:
                return True

        # 默认：如果状态码是 200 且不在登录页面，认为登录成功
        return response.status_code == 200 and "/login" not in response.url

    def get_cookies_string(self) -> str:
        """
        获取当前会话的 Cookie 字符串

        Returns:
            Cookie 字符串
        """
        if not self.session:
            return ""

        cookies = []
        for key, value in self.session.cookies.items():
            cookies.append(f"{key}={value}")

        return "; ".join(cookies)
