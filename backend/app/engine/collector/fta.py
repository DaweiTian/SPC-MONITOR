import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from .base import BaseCollector
from .utils import parse_datetime, load_breakpoint, save_breakpoint, build_connection_string
from backend.app.core.config import get_conf_path

logger = logging.getLogger(__name__)

BREAKPOINT_FILE = get_conf_path("fta_breakpoint.json")


class FTACollector(BaseCollector):
    """FTA (Perten) 数据采集器

    Perten 品牌乳品分析仪，数据库结构：
    - EstimateEvent: 样本事件（产品名、时间、样本号）
    - Estimate: 测量结果（指标名、预测值、报告值）
    - ProductSpecParameter: 规格限
    - AnalysisParameter: 指标定义
    """

    def __init__(
        self,
        connection_string: str,
        storage=None,
        use_pymssql: bool = True,
        db_config: Optional[Dict[str, Any]] = None,
        init_limit: int = 100,
        import_product_codes=None,
    ):
        super().__init__(storage, init_limit=init_limit, import_product_codes=import_product_codes)
        self.connection_string = connection_string
        self._use_pymssql = use_pymssql
        self._db_config = db_config or {}
        self._last_collect_time: Optional[datetime] = self._load_breakpoint()
        self._engine = None
        self._products_cache: Optional[List[Dict[str, str]]] = None
        self._indicators_cache: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def from_config(cls, db_config: dict, storage=None, init_limit: int = 100, product_codes=None):
        conn_str = build_connection_string(db_config)
        instance = cls(
            connection_string=conn_str,
            storage=storage,
            db_config=db_config,
            init_limit=init_limit,
            import_product_codes=product_codes,
        )
        return instance

    def _load_breakpoint(self) -> Optional[datetime]:
        ts = load_breakpoint(BREAKPOINT_FILE)
        return parse_datetime(ts) if ts else None

    def _save_breakpoint(self):
        if self._last_collect_time:
            save_breakpoint(BREAKPOINT_FILE, self._last_collect_time.isoformat())

    @staticmethod
    def _resolve_host(host: str) -> str:
        from backend.app.engine.collector.utils import resolve_host
        return resolve_host(host)

    def _get_connection(self):
        import pymssql
        server = self._db_config.get("server", "localhost")

        # Parse server\instance,port format
        # Example: XTZJ-20230331ga\Perten,1433
        host = server
        port = self._db_config.get("port")

        if "\\" in server:
            parts = server.split("\\")
            host = parts[0]
            instance_port = parts[1]
            if "," in instance_port:
                instance, port_str = instance_port.split(",", 1)
                if not port:
                    port = int(port_str)
        elif "," in server:
            host, port_str = server.split(",", 1)
            if not port:
                port = int(port_str)

        # 解析主机名到IP地址（解决中文主机名问题）
        host = FTACollector._resolve_host(host)

        kwargs = {
            "server": host,
            "database": self._db_config.get("database", "Pert_Application"),
        }

        auth_type = self._db_config.get("auth_type", "sql")
        if auth_type != "windows":
            kwargs["user"] = self._db_config.get("username", "sa")
            kwargs["password"] = self._db_config.get("password", "")
        # Windows 认证：不传 user/password，pymssql 自动使用 SSPI

        if port:
            kwargs["port"] = int(port)
        return pymssql.connect(**kwargs)

    def test_connection(self) -> bool:
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"FTA 数据库连接失败: {e}")
            return False

    def test_tables(self) -> Dict[str, Any]:
        result = {"success": False, "tables": {}, "message": ""}
        required = ["EstimateEvent", "Estimate", "AnalysisParameter", "Product"]
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sys.tables")
            existing_tables = {row[0] for row in cursor}
            conn.close()
            for t in required:
                result["tables"][t] = t in existing_tables
            if all(result["tables"].values()):
                result["success"] = True
                result["message"] = "FTA 表结构完整"
            else:
                missing = [t for t, ok in result["tables"].items() if not ok]
                result["message"] = f"缺少表: {', '.join(missing)}"
        except Exception as e:
            result["message"] = f"检查失败: {e}"
        return result

    def collect(self) -> Dict[str, Any]:
        now = datetime.now()
        try:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()

                # 查询新样本（条件作用在样本子查询上，保证 TOP N 按样本计数）
                where = ""
                params = ()
                where_conds = []
                if self._last_collect_time:
                    where_conds.append("ee0.AnalysisStartTime > %s")
                    params = (self._last_collect_time,)
                if self.import_product_codes is not None:
                    codes = sorted(self.import_product_codes)
                    if not codes:
                        return {
                            'new_records': 0,
                            'timestamp': now.isoformat(),
                        }
                    where_conds.append(
                        f"RTRIM(LTRIM(ee0.ProductSpecProfileName)) IN ({','.join(['%s'] * len(codes))})"
                    )
                    params = params + tuple(codes)
                if where_conds:
                    where = "WHERE " + " AND ".join(where_conds)

                # 先取 TOP n 个样本(estimateEvent)再 JOIN 展开指标行；
                # 增量批次先旧后新（ASC）+ 断点=本批 max，避免新增样本超限时中间样本永久漏采
                # （子查询无 TOP 时不能带 ORDER BY，T-SQL 限制）
                if self._last_collect_time:
                    top_clause = "TOP 200"
                    inner_order = "ORDER BY ee0.AnalysisStartTime ASC"
                elif self._is_unlimited():
                    top_clause = ""
                    inner_order = ""
                else:
                    top_clause = f"TOP {int(self.init_limit)}"
                    inner_order = "ORDER BY ee0.AnalysisStartTime DESC"
                sql = f"""
                    SELECT
                        ee.EstimateEventID,
                        ee.AnalysisStartTime,
                        ee.ProductSpecProfileName,
                        ee.SampleNumber,
                        e.ParameterTypeName,
                        e.PredictedResult,
                        e.ReportedResult,
                        e.UnitTypeName,
                        ee.AnalysisComment
                    FROM (
                        SELECT {top_clause} ee0.EstimateEventID
                        FROM EstimateEvent ee0
                        {where}
                        {inner_order}
                    ) sel
                    INNER JOIN EstimateEvent ee ON ee.EstimateEventID = sel.EstimateEventID
                    INNER JOIN Estimate e ON e.EstimateEventID = ee.EstimateEventID
                    ORDER BY ee.AnalysisStartTime DESC
                """

                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                rows = cursor.fetchall()
            finally:
                conn.close()

            records = []
            for row in rows:
                event_id = row[0]
                analysis_time = row[1]
                product_name = row[2]
                sample_number = row[3]
                parameter_name = row[4]
                predicted_result = row[5]
                reported_result = row[6]
                unit_type = row[7]
                analysis_comment = row[8] if len(row) > 8 else None

                if analysis_time is None or product_name is None or parameter_name is None:
                    continue

                if not self._product_allowed(product_name):
                    continue

                # 使用 ReportedResult 优先，否则 PredictedResult
                value = reported_result if reported_result is not None else predicted_result
                if value is None:
                    continue

                try:
                    value = float(value)
                except (ValueError, TypeError):
                    continue

                # Get correction value and apply
                product_code = product_name.strip()
                indicator_code = parameter_name.lower()
                correction = self._get_correction(product_code, indicator_code)
                raw_value = value
                value = round(value + correction, 4)

                if isinstance(analysis_time, datetime):
                    time_str = analysis_time.isoformat()
                else:
                    time_str = str(analysis_time)

                record = {
                    'indicator_code': indicator_code,
                    'indicator_name': parameter_name,
                    'product_code': product_code,
                    'product_name': product_name,
                    'value': value,
                    'raw_value': round(raw_value, 4),
                    'correction': correction,
                    'unit': unit_type or '',
                    'upper_limit': None,
                    'lower_limit': None,
                    'is_qualified': 1,
                    'sample_time': time_str,
                    'sample_id': sample_number.strip() if isinstance(sample_number, str) else (str(sample_number) if sample_number else None),
                    'remark': analysis_comment.strip() if isinstance(analysis_comment, str) and analysis_comment.strip() else None,
                }
                records.append(record)

            saved_count = 0
            if self.storage and records:
                saved_count = self.storage.save_data(records)

            if records:
                max_time = max(r['sample_time'] for r in records)
                parsed = parse_datetime(max_time)
                if parsed:
                    self._last_collect_time = parsed
                    self._save_breakpoint()

            return {
                'new_records': saved_count,
                'timestamp': now.isoformat(),
            }
        except Exception as e:
            logger.error(f"FTA 采集失败: {e}", exc_info=True)
            return {
                'new_records': 0,
                'error': str(e),
                'timestamp': now.isoformat(),
            }

    def get_products(self) -> List[Dict[str, str]]:
        if self._products_cache is not None:
            return self._products_cache
        try:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT ProductSpecProfileName
                    FROM EstimateEvent
                    WHERE ProductSpecProfileName IS NOT NULL
                    ORDER BY ProductSpecProfileName
                """)
                rows = cursor.fetchall()
            finally:
                conn.close()
            self._products_cache = [
                {'code': row[0].strip(), 'name': row[0]}
                for row in rows if row[0]
            ]
        except Exception as e:
            logger.error(f"FTA 获取产品列表失败: {e}")
            self._products_cache = None  # 不缓存失败结果，下次重试
        return self._products_cache or []

    def get_product_sample_counts(self) -> List[Dict[str, Any]]:
        """返回每个品项的可导入样本数 [{name, code, sample_count}]"""
        try:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT ProductSpecProfileName, COUNT(DISTINCT EstimateEventID) as cnt
                    FROM EstimateEvent
                    WHERE ProductSpecProfileName IS NOT NULL
                    GROUP BY ProductSpecProfileName
                """)
                rows = cursor.fetchall()
            finally:
                conn.close()
            result = [
                {
                    'name': row[0],
                    'code': str(row[0]).strip(),
                    'sample_count': int(row[1] or 0),
                }
                for row in rows if row[0]
            ]
            result.sort(key=lambda x: x['name'] or '')
            return result
        except Exception as e:
            logger.error(f"FTA 获取品项样本数失败: {e}")
            return []

    def get_indicators(self) -> List[Dict[str, Any]]:
        if self._indicators_cache is not None:
            return self._indicators_cache
        try:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT ParameterTypeName, UnitTypeName
                    FROM Estimate
                    WHERE ParameterTypeName IS NOT NULL
                    ORDER BY ParameterTypeName
                """)
                rows = cursor.fetchall()
            finally:
                conn.close()
            self._indicators_cache = [
                {'code': row[0].lower(), 'name': row[0], 'unit': row[1] or ''}
                for row in rows if row[0]
            ]
        except Exception as e:
            logger.error(f"FTA 获取指标列表失败: {e}")
            self._indicators_cache = None  # 不缓存失败结果，下次重试
        return self._indicators_cache or []

    def get_spec_limits(self, product_code: str = None) -> Dict[str, Dict[str, float]]:
        # FTA 的规格限存储在 ProductSpecParameter 表中
        # 可以后续扩展
        return {}

    def get_breakpoint(self) -> Dict[str, Any]:
        return {
            'last_collect_time': self._last_collect_time.isoformat() if self._last_collect_time else None,
        }

    def set_breakpoint(self, last_collect_time: str):
        self._last_collect_time = datetime.fromisoformat(last_collect_time)
        self._save_breakpoint()

    def close(self):
        if self._engine:
            self._engine.dispose()
            self._engine = None
