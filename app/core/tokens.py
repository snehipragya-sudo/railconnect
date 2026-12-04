
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import hashlib
import secrets

import jwt

from app.core.config import settings


ALGORITHM = "HS256"


def create_access_token(user_id: int, token_version: int = 0) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "jti": str(uuid4()),
        "ver": token_version,
        "iat": now,
        "exp": expire,
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
    )


def verify_access_token(token: str) -> int:
    payload = decode_access_token(token)

    user_id = payload.get("sub")

    if not user_id or not user_id.isdigit():
        raise ValueError("Invalid token subject")

    return int(user_id)


def get_token_jti(token: str) -> str:
    payload = decode_access_token(token)

    jti = payload.get("jti")

    if not isinstance(jti, str) or not jti:
        raise ValueError("Invalid token ID")

    return jti

def get_token_version(token: str) -> int:
    payload = decode_access_token(token)

    version = payload.get("ver")

    if type(version) is not int or version < 0:
        raise ValueError("Invalid token version")

    return version


def get_token_expiry(token: str) -> datetime:
    payload = decode_access_token(token)

    expiry = payload.get("exp")

    if expiry is None:
        raise ValueError("Token expiry missing")

    return datetime.fromtimestamp(expiry, tz=timezone.utc)
def create_password_reset_token() -> str:
    return secrets.token_urlsafe(32)


def hash_password_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()