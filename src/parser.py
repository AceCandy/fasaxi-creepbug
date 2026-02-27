"""
HTML 解析模块

负责解析 HTML 页面，提取排行榜标题数据
"""

import logging
import re
from typing import List, Dict, Any, Optional

from bs4 import BeautifulSoup

# 配置日志
logger = logging.getLogger(__name__)


class Parser:
    """HTML 解析器"""

    def __init__(self, html: str):
        """
        初始化解析器

        Args:
            html: HTML 内容
        """
        self.soup = BeautifulSoup(html, "lxml")

    def parse_rankings(self) -> List[Dict[str, Any]]:
        """
        解析排行榜数据

        javdb 排行榜页面结构：
        - 排行榜容器: div.movie-list 或 div.grid-wrapper
        - 每个项目: div.item 或 a.box
        - 标题: a 标签的 title 属性 或 .video-title 元素

        Returns:
            排行榜数据列表，每项包含 rank, code, title
        """
        results = []

        # 尝试多种可能的选择器
        # 选择器 1: 标准网格布局
        items = self.soup.select("div.movie-list .item, div.grid-wrapper .item")

        # 选择器 2: 链接列表布局
        if not items:
            items = self.soup.select("a.box, div.video-item")

        # 选择器 3: 通用排行榜布局
        if not items:
            items = self.soup.select("[class*='movie'] a, [class*='video'] a")

        logger.info(f"找到 {len(items)} 个排行项目")

        for idx, item in enumerate(items, start=1):
            try:
                entry = self._parse_item(item, idx)
                if entry:
                    results.append(entry)
            except Exception as e:
                logger.warning(f"解析第 {idx} 项时出错: {e}")
                continue

        return results

    def _parse_item(self, item, rank: int) -> Optional[Dict[str, Any]]:
        """
        解析单个排行项目

        Args:
            item: BeautifulSoup 元素
            rank: 排名

        Returns:
            解析后的数据字典
        """
        # 获取标题和番号 - 重新设计的逻辑
        title = None
        code = None

        # 1. 尝试从 .video-title 获取
        title_elem = item.select_one(".video-title, .title, .name")
        if title_elem:
            # 优先从 strong 标签获取番号
            strong_elem = title_elem.select_one("strong")
            if strong_elem:
                code = strong_elem.get_text(strip=True).upper()
            
            # 获取完整标题文本
            title = title_elem.get_text(strip=True)

        # 2. 如果没有标题，尝试从 a 标签获取
        if not title:
            link = item if item.name == "a" else item.select_one("a")
            if link:
                title = link.get("title", "").strip()

        # 3. 提取番号 (Code)
        if not code and title:
            # 常用正则匹配番号格式 (如: ABC-123, ABC123, ABCD-1234)
            # 这里的正则包含了对空格、连字符的处理
            code_match = re.search(r"([A-Z0-9]{2,10}-?[0-9]{2,10})", title.upper())
            if code_match:
                code = code_match.group(1)

        # 4. 保底方案：从 UID 元素获取
        if not code:
            uid_elem = item.select_one(".uid, .code, .video-id, .number")
            if uid_elem:
                code = uid_elem.get_text(strip=True).upper()

        # 5. 最后手段：从链接中提取内部 ID
        if not code:
            link = item if item.name == "a" else item.select_one("a")
            if link:
                href = link.get("href", "")
                code_match = re.search(r"/v/([A-Za-z0-9-]+)", href)
                if code_match:
                    code = code_match.group(1).upper()

        if not title:
            return None

        return {
            "rank": rank,
            "code": code or "N/A",
            "title": title,
        }

    def has_next_page(self) -> bool:
        """
        检查是否存在下一页

        Returns:
            是否有下一页
        """
        # 查找分页元素
        pagination = self.soup.select_one(".pagination, .pager, nav[aria-label*='pagination']")
        if not pagination:
            return False

        # 查找 "下一页" 或 "next" 链接
        next_link = pagination.select_one(
            "a.next, a:contains('下一页'), a:contains('Next'), li.next a, a[rel='next']"
        )

        return next_link is not None and not next_link.get("disabled")

    def get_next_page_url(self) -> Optional[str]:
        """
        获取下一页 URL

        Returns:
            下一页的 URL，如果没有则返回 None
        """
        pagination = self.soup.select_one(".pagination, .pager")
        if not pagination:
            return None

        next_link = pagination.select_one("a.next, li.next a, a[rel='next']")
        if next_link:
            return next_link.get("href")

        return None
