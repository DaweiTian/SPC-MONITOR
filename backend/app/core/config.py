from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path
import json
import os
import shutil
import sys

# ---- 用户数据目录（重装/热更不丢失） ----
# 优先级：
#   1. 环境变量 FT1_USER_DATA
#   2. %LOCALAPPDATA%\ft1-monitor（Windows）或 ~/.local/share/ft1-monitor
# 用户可写配置（规格限/排除备注/品项等）统一放 conf/，避免被安装包覆盖。

# 这些文件随安装包分发仅作「首次默认值」，之后由用户修改并持久化
_USER_CONFIG_FILES = (
    "excluded_remarks.json",
    "spec_limits.json",
    "product_categories.json",
    "prediction_config.json",
    "product_indicators.json",
    "product_status.json",
    "alias_config.json",
    "alert_rules.json",
    "runtime_config.json",
    "monitor_start.json",
    "db_mapping.json",
    "db_config.json",
    "mdb_config.json",
    "fta_config.json",
    "instrument_config.json",
    "server_config.json",
    "devices.json",
    "ui_preferences.json",
    "sqlserver_breakpoint.json",
    "fta_breakpoint.json",
    "mdb_breakpoint.json",
)


def get_user_data_dir() -> Path:
    """持久化用户数据目录（跨重装保留）。"""
    env = os.environ.get("FT1_USER_DATA")
    if env:
        p = Path(env)
        p.mkdir(parents=True, exist_ok=True)
        return p
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        p = Path(base) / "ft1-monitor"
    else:
        p = Path.home() / ".local" / "share" / "ft1-monitor"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_user_conf_dir() -> Path:
    d = get_user_data_dir() / "conf"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---- conf/ 目录路径解析 ----
# 优先级：
#   1. CWD/conf（run.py 将 CWD 设为 exe 目录）
#   2. 可执行文件旁 conf/（打包模式：ft1-backend/conf）
#   3. __file__/../../../conf（开发：backend/app/core → backend/conf）
# 用户配置读写优先走 get_user_conf_dir()，安装目录 conf/ 仅作默认值/迁移源。

def _find_conf_dir() -> Path:
    """定位 conf/ 配置目录（安装目录默认值）。"""
    candidates = [
        Path.cwd() / "conf",
    ]
    try:
        exe_dir = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
        # 打包：exe 在 ft1-backend/，conf 在同级
        candidates.append(exe_dir / "conf")
        # Nuitka _internal：上溯一级
        candidates.append(exe_dir.parent / "conf")
    except Exception:
        pass
    # 开发：backend/app/core/config.py → backend/conf
    candidates.append(Path(__file__).resolve().parent.parent.parent / "conf")

    seen = set()
    for p in candidates:
        rp = p.resolve() if p.exists() else p
        if rp in seen:
            continue
        seen.add(rp)
        if p.is_dir():
            return p
    import logging
    logging.getLogger(__name__).warning(
        f"conf/ directory not found in any candidate: {[str(p) for p in candidates]}"
    )
    return candidates[0]


_CONF_DIR = _find_conf_dir()
_MIGRATED = False


def _migrate_user_configs() -> None:
    """首次启动：把安装目录已有用户配置拷贝到持久化目录（不覆盖已有）。"""
    global _MIGRATED
    if _MIGRATED:
        return
    try:
        user_conf = get_user_conf_dir()
        for name in _USER_CONFIG_FILES:
            dest = user_conf / name
            if dest.exists():
                continue
            src = _CONF_DIR / name
            if src.exists() and src.resolve() != dest.resolve():
                tmp = dest.with_name(dest.name + ".tmp")
                shutil.copy2(src, tmp)
                os.replace(tmp, dest)
        _MIGRATED = True
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"迁移用户配置失败: {e}")


def get_conf_path(filename: str) -> str:
    """返回用户配置路径（优先持久化目录）。供 open() 使用。"""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError(f"Invalid config filename: {filename}")
    try:
        user_conf = get_user_conf_dir()
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"用户配置目录不可用，降级返回安装目录 conf: {e}")
        return str(_CONF_DIR / filename)
    _migrate_user_configs()
    return str(user_conf / filename)


def get_default_conf_path(filename: str) -> str:
    """返回安装目录默认配置路径（只读默认值）。"""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError(f"Invalid config filename: {filename}")
    return str(_CONF_DIR / filename)



# ---- 服务器配置 ----

SERVER_CONFIG_FILE = get_conf_path("server_config.json")


class Settings(BaseSettings):
    app_name: str = "液奶过程监控系统"
    debug: bool = False
    database_url: str = "sqlite:///data/monitor.db"

    # SQL Server 配置
    sqlserver_enabled: bool = False
    sqlserver_server: str = ""
    sqlserver_database: str = ""
    sqlserver_username: str = ""
    sqlserver_password: str = ""
    sqlserver_driver: str = "pymssql"
    sqlserver_auth_type: str = "windows"
    sqlserver_timeout: int = 30

    # 采集配置
    collect_interval_minutes: int = 5
    max_interval_minutes: int = 300
    spc_window_size: int = 30
    cpk_min_threshold: float = 1.33
    data_retention_days: int = 90

    # 预警配置
    alert_sound_enabled: bool = True
    alert_popup_enabled: bool = True

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

def get_server_config() -> dict:
    """
    从 server_config.json 读取服务器配置
    返回: {"host": str, "port": int, "shared_password": str}
    默认值: {"host": "127.0.0.1", "port": 18080, "shared_password": ""}
    """
    default_config = {"host": "127.0.0.1", "port": 18080, "shared_password": ""}

    try:
        if Path(SERVER_CONFIG_FILE).exists():
            with open(SERVER_CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return {
                    "host": config.get("host", default_config["host"]),
                    "port": int(config.get("port", default_config["port"])),
                    "shared_password": config.get("shared_password", default_config["shared_password"])
                }
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"读取 server_config.json 失败，使用默认配置: {e}")

    return default_config
