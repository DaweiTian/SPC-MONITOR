from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import json
import os
import logging
from backend.app.core.config import get_conf_path

logger = logging.getLogger(__name__)


SPEC_LIMITS_FILE = get_conf_path("spec_limits.json")


class BaseCollector(ABC):
    """采集器基类"""

    def __init__(self, storage=None, init_limit: int = 100, import_product_codes=None):
        self.storage = storage
        # init_limit: 0/None 表示不限条数（全部导入）
        self.init_limit = init_limit
        if import_product_codes is None:
            self.import_product_codes = None
        else:
            codes = {str(c).strip() for c in import_product_codes if str(c).strip()}
            if not codes:
                # 语义保留：空列表/全空白等价于不限品项，但要显式告警
                logger.warning("product_codes 为空或全空白，按未限制品项处理")
                self.import_product_codes = None
            else:
                self.import_product_codes = codes
        self._correction_cache: Dict[str, Dict[str, float]] | None = None
        self._correction_mtime: float = 0

    def _is_unlimited(self) -> bool:
        return self.init_limit is None or self.init_limit <= 0

    def _sample_limit(self) -> Optional[int]:
        """返回样本数上限；None 表示全部导入"""
        return None if self._is_unlimited() else int(self.init_limit)

    def _product_allowed(self, product_name: Any) -> bool:
        if self.import_product_codes is None:
            return True
        return str(product_name).strip() in self.import_product_codes

    def _load_correction_values(self) -> Dict[str, Dict[str, float]]:
        """从 spec_limits.json 加载修正值配置（带 mtime 缓存）"""
        try:
            mtime = os.path.getmtime(SPEC_LIMITS_FILE)
            if self._correction_cache is not None and mtime == self._correction_mtime:
                return self._correction_cache
            with open(SPEC_LIMITS_FILE, 'r', encoding='utf-8') as f:
                raw = json.load(f)
                result = {}
                for product_code, indicators in raw.items():
                    if not isinstance(indicators, dict):
                        continue
                    corrections = {}
                    for indicator_code, limits in indicators.items():
                        if isinstance(limits, dict) and "correction" in limits:
                            corrections[indicator_code] = limits["correction"]
                    if corrections:
                        result[product_code] = corrections
                self._correction_cache = result
                self._correction_mtime = mtime
                return result
        except (FileNotFoundError, json.JSONDecodeError, PermissionError) as e:
            logger.warning(f"加载修正值配置失败: {e}")
            return {}

    def _apply_correction(self, value: float, product_code: str, indicator_code: str) -> float:
        """应用修正值到原始值"""
        corrections = self._load_correction_values()
        product_corrections = corrections.get(product_code, {})
        correction = product_corrections.get(indicator_code, 0.0)
        return round(value + correction, 4)

    def _get_correction(self, product_code: str, indicator_code: str) -> float:
        """获取修正值"""
        corrections = self._load_correction_values()
        product_corrections = corrections.get(product_code, {})
        return product_corrections.get(indicator_code, 0.0)

    @abstractmethod
    def collect(self) -> Dict[str, Any]:
        """执行数据采集"""
        pass

    @abstractmethod
    def get_breakpoint(self) -> Dict[str, Any]:
        """获取断点信息"""
        pass

    @abstractmethod
    def set_breakpoint(self, last_collect_time: str):
        """设置断点"""
        pass

    @abstractmethod
    def get_spec_limits(self, product_code: str = None) -> Dict[str, Dict[str, float]]:
        """获取规格限配置"""
        pass

    @abstractmethod
    def get_products(self) -> List[Dict[str, str]]:
        """获取品项列表"""
        pass

    @abstractmethod
    def get_indicators(self) -> List[Dict[str, Any]]:
        """获取指标列表"""
        pass
