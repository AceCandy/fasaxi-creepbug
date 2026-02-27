"""
浏览器自动化爬虫模块

使用 Playwright 模拟真实浏览器，绕过反爬虫机制
"""

import asyncio
import logging
import os
from typing import Optional, List, Dict, Any

from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from dotenv import load_dotenv

import json
from .config import BASE_URL, RANKING_URL, DEFAULT_PARAMS, COOKIES_FILE
from .parser import Parser

# 加载环境变量
load_dotenv()

# 配置日志
logger = logging.getLogger(__name__)


class BrowserScraper:
    """基于浏览器的爬虫"""

    def __init__(
        self,
        headless: bool = True,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        """
        初始化浏览器爬虫

        Args:
            headless: 是否无头模式
            username: 用户名（如不提供则从环境变量读取）
            password: 密码（如不提供则从环境变量读取）
        """
        self.headless = headless
        self.username = username or os.getenv("JAVDB_USERNAME")
        self.password = password or os.getenv("JAVDB_PASSWORD")
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._logged_in = False

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
        return False

    async def save_cookies(self) -> None:
        """保存 Cookie 到本地文件"""
        if self.context:
            try:
                cookies = await self.context.cookies()
                with open(COOKIES_FILE, 'w', encoding='utf-8') as f:
                    json.dump(cookies, f)
                logger.info(f"✅ Cookie 已成功保存到: {COOKIES_FILE}")
            except Exception as e:
                logger.error(f"❌ 保存 Cookie 失败: {e}")

    async def load_cookies(self) -> bool:
        """从本地文件加载 Cookie"""
        if os.path.exists(COOKIES_FILE) and self.context:
            try:
                with open(COOKIES_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                await self.context.add_cookies(cookies)
                logger.info("✅ 已从本地加载 Cookie")
                return True
            except Exception as e:
                logger.warning(f"加载 Cookie 失败: {e}")
        return False

    async def _handle_over18_modal(self) -> None:
        """处理 18 岁确认弹窗"""
        try:
            # 等待一小会儿让弹窗出现
            await asyncio.sleep(1)
            # 查找弹窗中的确认按钮
            modal_button = await self.page.query_selector('.over18-modal .button.is-success, .over18-button, button:has-text("是"), button:has-text("Yes"), a:has-text("進入")')
            if modal_button:
                logger.info("找到 18 岁确认弹窗，正在点击确认...")
                await modal_button.click()
                await asyncio.sleep(1)
        except Exception as e:
            logger.debug(f"处理弹窗时发生错误（可能弹窗未出现）: {e}")

    async def start(self) -> None:
        """启动浏览器"""
        logger.info("正在启动浏览器...")
        self.playwright = await async_playwright().start()
        
        # 启动 Chromium 浏览器
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',  # 隐藏自动化特征
            ]
        )

        # 创建浏览器上下文
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='zh-CN',
            timezone_id='Asia/Shanghai',
        )

        # 尝试从本地加载 Cookie
        await self.load_cookies()

        # 创建页面
        self.page = await self.context.new_page()

        # 隐藏 webdriver 特征
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        logger.info("✅ 浏览器启动成功")

    async def login(self) -> bool:
        """
        执行登录

        Returns:
            登录是否成功
        """
        if not self.username or not self.password:
            logger.warning("未提供登录凭证，跳过登录")
            return False

        if not self.page:
            logger.error("浏览器未启动")
            return False

        try:
            logger.info("正在访问登录页面...")
            login_url = f"{BASE_URL}/login"

            # 访问登录页面
            await self.page.goto(login_url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(2)  # 等待页面完全加载

            # 处理 18 岁弹窗
            await self._handle_over18_modal()

            # 检查是否有验证码或 Cloudflare 挑战
            logger.info("等待页面加载完成...")
            await asyncio.sleep(3)

            # 查找用户名和密码输入框
            # 优先使用从页面源码确认的 ID 和 Name
            username_selectors = [
                'input#email',
                'input[name="email"]',
                '#email',
                '.form-panel input[name="email"]',
            ]

            password_selectors = [
                'input#password',
                'input[name="password"]',
                '#password',
            ]

            # 填写用户名
            username_input = None
            for selector in username_selectors:
                try:
                    username_input = await self.page.wait_for_selector(selector, timeout=5000)
                    if username_input:
                        logger.debug(f"找到用户名输入框: {selector}")
                        break
                except:
                    continue

            if not username_input:
                logger.error("未找到用户名输入框")
                await self.page.screenshot(path="login_no_username.png")
                return False

            await username_input.fill(self.username)
            logger.info(f"已填写用户名: {self.username}")

            # 填写密码
            password_input = None
            for selector in password_selectors:
                try:
                    password_input = await self.page.wait_for_selector(selector, timeout=5000)
                    if password_input:
                        logger.debug(f"找到密码输入框: {selector}")
                        break
                except:
                    continue

            if not password_input:
                logger.error("未找到密码输入框")
                return False

            await password_input.fill(self.password)
            logger.info("已填写密码")

            # --- 处理验证码 ---
            try:
                # 使用精准的选择器
                captcha_img = await self.page.query_selector('img.rucaptcha-image, .rucaptcha-image')
                captcha_input = await self.page.query_selector('input[name="_rucaptcha"], .rucaptcha-input')

                if captcha_img and captcha_input:
                    logger.info("检测到图形验证码，正在尝试识别...")
                    # 确保图片已加载
                    await asyncio.sleep(1)
                    # 获取验证码图片的截图
                    img_bytes = await captcha_img.screenshot()
                    
                    try:
                        import ddddocr
                        ocr = ddddocr.DdddOcr(show_ad=False)
                        captcha_text = ocr.classification(img_bytes)
                        logger.info(f"验证码识别结果: {captcha_text}")
                        await captcha_input.fill(captcha_text)
                    except Exception as e:
                        logger.warning(f"验证码识别失败: {e}，请手动输入（如果开启了浏览器窗口）")
                        if not self.headless:
                            await asyncio.sleep(10) # 给用户留一点点时间
                else:
                    logger.debug("未检测到验证码，跳过")
            except Exception as e:
                logger.debug(f"处理验证码时发生错误: {e}")
            # --- 验证码处理结束 ---

            # 查找并点击登录按钮
            submit_selectors = [
                'input[name="commit"]',
                'input[value="登入"]',
                'form[action="/user_sessions"] input[type="submit"]',
                '.button.is-link',
                'input[type="submit"]',
            ]

            submit_button = None
            for selector in submit_selectors:
                try:
                    submit_button = await self.page.wait_for_selector(selector, timeout=5000)
                    if submit_button:
                        logger.debug(f"找到登录按钮: {selector}")
                        break
                except:
                    continue

            if not submit_button:
                logger.error("未找到登录按钮")
                # 截图方便排查
                await self.page.screenshot(path="login_error.png")
                return False

            # 点击登录按钮
            logger.info("正在提交登录表单...")
            await submit_button.click()

            # 等待导航完成，增加更长的超时
            try:
                # 优先等待 URL 变化
                await self.page.wait_for_url(lambda url: '/login' not in url, timeout=20000)
            except:
                # 如果 URL 没变，或者是异步登录，等一会儿
                await asyncio.sleep(5)

            # 再次处理可能出现的弹窗
            await self._handle_over18_modal()

            # 检查是否登录成功
            current_url = self.page.url
            # 强化检查逻辑：除了 URL 变化，还检查是否有标志性的登录后元素
            logout_btn = await self.page.query_selector('a[href*="logout"], a[data-method="delete"], .navbar-item:has-text("登出")')
            
            if '/login' not in current_url or logout_btn:
                logger.info("✅ 登录成功！")
                self._logged_in = True
                # 登录成功后保存 Cookie
                await self.save_cookies()
                return True
            else:
                logger.error(f"❌ 登录失败，当前页面: {current_url}")
                await self.page.screenshot(path="login_failed_page.png")
                return False

        except Exception as e:
            logger.error(f"登录过程中发生错误: {e}")
            return False

    async def fetch_rankings(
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
        if not self.page:
            logger.error("浏览器未启动")
            return None

        try:
            # 构建 URL
            url = f"{RANKING_URL}?p={period}&t={category}"
            logger.info(f"正在访问排行榜: {url}")

            # 访问页面
            await self.page.goto(url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(2)  # 等待动态内容加载

            # 处理可能出现的 18 岁弹窗
            await self._handle_over18_modal()

            # 获取页面内容
            html = await self.page.content()
            logger.info(f"✅ 成功获取页面内容，长度: {len(html)} 字符")

            return html

        except Exception as e:
            logger.error(f"获取排行榜页面失败: {e}")
            return None

    async def scrape_rankings(
        self,
        period: str = "monthly",
        category: str = "censored",
    ) -> List[Dict[str, Any]]:
        """
        完整的爬取流程：检测/登录 + 获取 + 解析

        Args:
            period: 排行周期
            category: 分类

        Returns:
            排行榜数据列表
        """
        # 1. 检查是否已经登录（通过加载的 Cookie）
        if not self._logged_in:
            logger.info("正在检查登录状态...")
            # 访问一个需要登录的页面或者首页来验证
            try:
                await self.page.goto(BASE_URL, wait_until='networkidle', timeout=20000)
                await self._handle_over18_modal()
                # 查找是否存在登出按钮
                logout_elem = await self.page.query_selector('a[href*="logout"], a[data-method="delete"]')
                if logout_elem:
                    logger.info("✅ Cookie 有效，已自动登录")
                    self._logged_in = True
                else:
                    logger.info("未检测到登录状态")
            except Exception as e:
                logger.debug(f"检查登录状态时出错: {e}")

        # 2. 如果未登录且有凭证，则执行登录
        if not self._logged_in and self.username and self.password:
            await self.login()

        # 3. 获取页面
        html = await self.fetch_rankings(period, category)
        if not html:
            return []

        # 解析数据
        logger.info("正在解析页面...")
        parser = Parser(html)
        rankings = parser.parse_rankings()

        logger.info(f"✅ 成功解析 {len(rankings)} 条排行数据")
        return rankings

    async def close(self) -> None:
        """关闭浏览器"""
        try:
            if self.page:
                await self.page.close()
                self.page = None
            if self.context:
                await self.context.close()
                self.context = None
            if self.browser:
                await self.browser.close()
                self.browser = None
            if hasattr(self, 'playwright') and self.playwright:
                await self.playwright.stop()
                self.playwright = None
        except Exception as e:
            logger.debug(f"关闭浏览器时发生异常: {e}")
        logger.info("浏览器已关闭")


# 同步包装函数
def scrape_with_browser(
    period: str = "monthly",
    category: str = "censored",
    headless: bool = True,
) -> List[Dict[str, Any]]:
    """
    同步方式运行浏览器爬虫

    Args:
        period: 排行周期
        category: 分类
        headless: 是否无头模式

    Returns:
        排行榜数据列表
    """
    async def _run():
        async with BrowserScraper(headless=headless) as scraper:
            return await scraper.scrape_rankings(period, category)

    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_run())
    finally:
        # 清理所有待处理的异步生成器和任务，避免 Event loop is closed 警告
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        except Exception:
            pass
        loop.close()
