import uuid

from fastapi import HTTPException, status

from services.auth.models.machine import Machine
from services.auth.models.user import Role, User
from services.auth.repositories.machine import MachineRepository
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
    def __init__(self, repo: UserRepository, machine_repo: MachineRepository | None = None):
        self.repo = repo
        self.machine_repo = machine_repo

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

        if req.fingerprint_hash and self.machine_repo:
            existing = await self.machine_repo.get_by_hash(req.fingerprint_hash)
            if existing:
                if str(existing.user_id) != str(user.id):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Esta máquina ya está registrada para otro usuario",
                    )
                await self.machine_repo.touch(existing)
            else:
                machine = Machine(
                    user_id=user.id,
                    fingerprint_hash=req.fingerprint_hash,
                    fingerprint_mac=req.fingerprint_mac,
                    fingerprint_disk=req.fingerprint_disk,
                    fingerprint_board=req.fingerprint_board,
                )
                await self.machine_repo.create(machine)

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
