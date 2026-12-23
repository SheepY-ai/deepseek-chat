"""密码哈希、JWT 签发/解析与 FastAPI Bearer 鉴权依赖。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User

ALGORITHM = "HS256"
BCRYPT_MAX_PASSWORD_BYTES = 72

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# auto_error=False：缺少/格式错误的 Authorization 头由下面的依赖统一返回 401
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """使用 bcrypt 生成密码哈希。"""
    if len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("密码 UTF-8 编码后不能超过 72 字节")
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """校验明文密码与哈希是否匹配，异常输入一律视为不匹配。"""
    try:
        return pwd_context.verify(plain_password, password_hash)
    except (TypeError, ValueError):
        return False


def create_access_token(user_id: int, expires_hours: int | None = None) -> str:
    """签发 HS256 JWT，sub 为用户 ID。"""
    now = datetime.now(timezone.utc)
    hours = settings.jwt_expire_hours if expires_hours is None else expires_hours
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(hours=hours),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    """解析并校验 JWT，成功返回用户 ID，失败返回 None。"""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
        )
        subject = payload.get("sub")
        if subject is None:
            return None
        user_id = int(subject)
        return user_id if user_id > 0 else None
    except (JWTError, TypeError, ValueError):
        return None


def _unauthorized(detail: str = "未认证或登录已过期") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """FastAPI 鉴权依赖：校验 Bearer token 并返回当前用户，失败抛 401。"""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise _unauthorized("缺少或无效的认证信息")

    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise _unauthorized()

    user = db.get(User, user_id)
    if user is None:
        raise _unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
