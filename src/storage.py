"""
数据存储模块

负责将爬取的数据保存为 JSON 或 CSV 格式
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from .config import OUTPUT_DIR, RANKING_URL, DEFAULT_PARAMS

# 配置日志
logger = logging.getLogger(__name__)


class Storage:
    """数据存储管理器"""

    def __init__(self, output_dir: Path = OUTPUT_DIR):
        """
        初始化存储管理器

        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = Path(output_dir)
        self._ensure_output_dir()

    def _ensure_output_dir(self) -> None:
        """确保输出目录存在"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.debug(f"输出目录: {self.output_dir}")

    def _build_metadata(self, titles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        构建元数据

        Args:
            titles: 标题数据列表

        Returns:
            包含元数据的完整数据结构
        """
        source_url = f"{RANKING_URL}?p={DEFAULT_PARAMS['p']}&t={DEFAULT_PARAMS['t']}"

        return {
            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": source_url,
            "period": DEFAULT_PARAMS["p"],
            "category": DEFAULT_PARAMS["t"],
            "total_count": len(titles),
            "titles": titles,
        }

    def save_json(
        self,
        data: List[Dict[str, Any]],
        filename: str = "rankings.json",
    ) -> Path:
        """
        保存为 JSON 格式

        Args:
            data: 标题数据列表
            filename: 输出文件名

        Returns:
            输出文件路径
        """
        output_path = self.output_dir / filename
        full_data = self._build_metadata(data)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(full_data, f, ensure_ascii=False, indent=2)

        logger.info(f"数据已保存到: {output_path}")
        return output_path

    def save_csv(
        self,
        data: List[Dict[str, Any]],
        filename: str = "rankings.csv",
    ) -> Path:
        """
        保存为 CSV 格式

        Args:
            data: 标题数据列表
            filename: 输出文件名

        Returns:
            输出文件路径
        """
        output_path = self.output_dir / filename

        if not data:
            logger.warning("没有数据可保存")
            return output_path

        # 获取字段名
        fieldnames = list(data[0].keys())

        with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        logger.info(f"数据已保存到: {output_path}")
        return output_path

    def save_codes_only(
        self,
        data: List[Dict[str, Any]],
        filename: str = "codes.txt",
    ) -> Path:
        """
        只保存番号列表（JSON 列表格式，例如 ["a", "b"]）

        Args:
            data: 标题数据列表
            filename: 输出文件名

        Returns:
            输出文件路径
        """
        output_path = self.output_dir / filename

        if not data:
            logger.warning("没有数据可保存")
            return output_path

        # 提取所有番号
        codes = [item.get("code", "N/A") for item in data]

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(codes, f, ensure_ascii=False)

        logger.info(f"番号列表已保存到: {output_path} (共 {len(codes)} 个，格式为列表)")
        return output_path

    def save(
        self,
        data: List[Dict[str, Any]],
        format: str = "json",
        filename: str = None,
    ) -> Path:
        """
        保存数据

        Args:
            data: 标题数据列表
            format: 输出格式 (json/csv/codes)
            filename: 自定义文件名（可选）

        Returns:
            输出文件路径
        """
        format_lower = format.lower()
        
        if format_lower == "csv":
            return self.save_csv(data, filename or "rankings.csv")
        elif format_lower == "codes":
            return self.save_codes_only(data, filename or "codes.txt")
        else:
            return self.save_json(data, filename or "rankings.json")
