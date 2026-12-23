"""应用配置：统一从 backend/.env 读取，不在代码中写死密钥。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# backend/app/config.py -> backend/.env
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

# 已存在的环境变量优先，便于部署/测试时覆盖 .env 中的值
load_dotenv(dotenv_path=ENV_FILE, override=False)

# 未配置 CORS_ORIGINS 时使用 Vite 本地开发默认地址；可在 .env 中覆盖
DEFAULT_CORS_ORIGINS: tuple[str, ...] = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def _require(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise RuntimeError(f"缺少必需配置项 {name}，请检查 {ENV_FILE}")
    return value


def _require_int(name: str) -> int:
    raw = _require(name).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"配置项 {name} 必须是整数，当前值为 {raw!r}") from exc


def _parse_origins(raw: str) -> tuple[str, ...]:
    return tuple(
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip()
    )


@dataclass(frozen=True)
class Settings:
    llm_base_url: str
    llm_api_key: str
    model_flash: str
    model_pro: str

    jwt_secret: str
    jwt_expire_hours: int

    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_db: str

    cors_origins: tuple[str, ...]


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    jwt_expire_hours = _require_int("JWT_EXPIRE_HOURS")
    if jwt_expire_hours <= 0:
        raise RuntimeError("配置项 JWT_EXPIRE_HOURS 必须大于 0")

    mysql_port = _require_int("MYSQL_PORT")
    if not 1 <= mysql_port <= 65535:
        raise RuntimeError("配置项 MYSQL_PORT 必须在 1-65535 之间")

    cors_raw = os.getenv("CORS_ORIGINS", "").strip()
    cors_origins = _parse_origins(cors_raw) if cors_raw else DEFAULT_CORS_ORIGINS

    return Settings(
        llm_base_url=_require("LLM_BASE_URL").strip(),
        llm_api_key=_require("LLM_API_KEY"),
        model_flash=_require("MODEL_FLASH").strip(),
        model_pro=_require("MODEL_PRO").strip(),
        jwt_secret=_require("JWT_SECRET"),
        jwt_expire_hours=jwt_expire_hours,
        mysql_host=_require("MYSQL_HOST").strip(),
        mysql_port=mysql_port,
        mysql_user=_require("MYSQL_USER").strip(),
        mysql_password=_require("MYSQL_PASSWORD"),
        mysql_db=_require("MYSQL_DB").strip(),
        cors_origins=cors_origins,
    )


settings = load_settings()
