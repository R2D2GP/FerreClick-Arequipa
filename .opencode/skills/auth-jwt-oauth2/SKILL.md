---
name: auth-jwt-oauth2
description: Autenticación JWT/OAuth2 con FastAPI para Ferre Click. Use cuando necesite implementar login, registro, JWT access/refresh tokens, RBAC middleware, rate limiting, bcrypt password hashing, o validación de fingerprint de máquina.
---

# auth-jwt-oauth2

Skill para autenticación y autorización con JWT y OAuth2.

## JWT creation/verification
```python
from datetime import datetime, timedelta
from jose import jwt, JWTError

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = 30  # minutes
REFRESH_TOKEN_EXPIRE = 7  # days

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
```

## OAuth2 con FastAPI
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Token inválido")
    return payload
```

## RBAC middleware
```python
from functools import wraps

def require_role(*roles: str):
    async def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Sin permisos")
        return current_user
    return role_checker

# Uso
@app.get("/api/v1/admin/dashboard")
async def admin_dashboard(user=Depends(require_role("admin"))):
    ...
```

## Rate limiting
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, ...):
    ...
```

## bcrypt password hashing
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
```

## Fingerprint validation
- Header obligatorio: `X-Machine-Fingerprint`
- Validar antes que credenciales
- Regla 2-de-3 (MAC + disk + board)
- Máximo 3 máquinas activas

## Agentes que usan esta skill
- seguridad
- backend

## Referencias
- `inicio/plans/05-arquitectura-objetivo.md` (sección fingerprint)
