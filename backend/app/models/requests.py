from pydantic import BaseModel, Field, constr
from typing import Optional, Dict, Any


class DBConfigRequest(BaseModel):
    enabled: bool = False
    source_type: str = "sqlserver"
    auth_type: str = "windows"
    server: str = ""
    database: str = ""
    username: str = ""
    password: str = ""
    driver: str = "pymssql"
    timeout: int = Field(30, ge=1, le=300)


class MDBConfigRequest(BaseModel):
    enabled: bool = False
    mdb_path: str = ""
    sample_table: str = "Sample"
    product_table: str = "Product"
    component_table: str = "Component"
    prediction_table: str = "Prediction"
    time_column: str = "DateTime"
    product_ref_column: str = "ProdRef"
    product_name_column: str = "Name"
    component_ref_column: str = "CompRef"
    component_name_column: str = "Name"
    value_column: str = "Value"
    indicators: Dict[str, str] = {}


class FTAConfigRequest(BaseModel):
    enabled: bool = False
    server: str = ""
    database: str = ""
    auth_type: str = "sql"
    username: str = ""
    password: str = ""
    driver: str = "pymssql"
    timeout: int = Field(30, ge=1, le=300)


class InstrumentSwitchRequest(BaseModel):
    instrument_id: str = Field(..., pattern="^(mock|ft1|ft120|fta)$")
    init_limit: int = Field(100, ge=0, le=10_000_000, description="首次导入样本数上限；0 表示全部导入")
    reset_breakpoint: bool = Field(
        False,
        description="清除采集断点后按 init_limit 重新导入（UI 切换/重导时应为 true）",
    )
    product_codes: Optional[list[constr(max_length=256)]] = Field(
        None,
        max_length=500,
        description="仅导入指定品项（品项名称）；null 或 [] 均表示不限制品项",
    )


class ReimportRequest(BaseModel):
    init_limit: int = Field(100, ge=0, le=10_000_000, description="重新导入的样本数上限；0 表示全部")
    product_codes: Optional[list[constr(max_length=256)]] = Field(
        None,
        max_length=500,
        description="仅导入指定品项；null 或 [] 均表示不限制品项",
    )


class UpdateConfigRequest(BaseModel):
    default_frequency_minutes: Optional[int] = Field(None, ge=1, le=1440)
    max_frequency_minutes: Optional[int] = Field(None, ge=1, le=1440)
    spc_window_size: Optional[int] = Field(None, ge=5, le=1000)
    cpk_min_threshold: Optional[float] = Field(None, ge=0, le=10)
    alert_sound_enabled: Optional[bool] = None
    alert_popup_enabled: Optional[bool] = None
    data_retention_days: Optional[int] = Field(None, ge=1, le=3650)


class SpecLimitRequest(BaseModel):
    product_code: str
    indicator_code: str
    lsl: Optional[float] = None
    usl: Optional[float] = None
    target: Optional[float] = None


class AliasRequest(BaseModel):
    aliases: Dict[str, str]


class ProductStatusRequest(BaseModel):
    products: Dict[str, bool]


class ProductCategoryRequest(BaseModel):
    category: str


class FieldMappingRequest(BaseModel):
    table_name: str = ""
    time_column: str = ""
    product_column: str = ""
    sample_column: str = ""
    indicators: Dict[str, Any] = {}
