
# utils/jwt.py
from datetime import datetime, timedelta
import os
from jose import jwt, JWTError

_configured_secret = os.getenv("JWT_SECRET_KEY")
_app_environment = os.getenv("APP_ENV", "production").lower()
if not _configured_secret and _app_environment not in {"development", "test"}:
    raise RuntimeError("JWT_SECRET_KEY must be configured in production")
if _configured_secret and _app_environment == "production" and len(_configured_secret) < 32:
    raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters in production")
SECRET_KEY = _configured_secret or "your_secret_key"  # Keep existing local development behavior.
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

def create_access_token(data: dict, expires_delta: int = ACCESS_TOKEN_EXPIRE_MINUTES):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_delta)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_access_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
