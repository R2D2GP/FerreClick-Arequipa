import uuid

from fastapi import HTTPException, status

from services.auth.models.user import Role, User
from services.auth.repositories.user import UserRepository
from services.auth.schemas.auth import LoginRequest, RegisterRequest
from services.shared.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


class AuthService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    async def register(self, req: RegisterRequest) -> dict:
        existing = await self.repo.get_by_username(req.username)
        if existing:
            raise HTTPException(status_code=400, detail="El usuario ya existe")

        role = await self.repo.get_role_by_name("cajero")
        if not role:
            role = Role(id=uuid.uuid4(), name="cajero", description="Cajero de tienda")
            role = await self.repo.create_role(role)

        user = User(
            id=uuid.uuid4(),
            username=req.username,
            full_name=req.full_name,
            email=req.email,
            hashed_password=hash_password(req.password),
            role_id=role.id,
        )
        user = await self.repo.create(user)
        return {
            "id": str(user.id),
            "username": user.username,
            "full_name": user.full_name,
            "email": user.email,
            "role": role.name,
        }

    async def login(self, req: LoginRequest) -> dict:
        user = await self.repo.get_by_username(req.username)
        if not user or not verify_password(req.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales inválidas",
            )
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Usuario inactivo")

        token_data = {"sub": str(user.id), "username": user.username, "role": "cajero"}
        return {
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Refresh token inválido")

        token_data = {
            "sub": payload["sub"],
            "username": payload["username"],
            "role": payload["role"],
        }
        return {
            "access_token": create_access_token(token_data),
            "refresh_token": create_refresh_token(token_data),
            "token_type": "bearer",
        }
