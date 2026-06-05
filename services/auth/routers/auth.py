from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from services.auth.dependencies import get_current_user_with_fingerprint
from services.auth.limiter import limiter
from services.auth.repositories.machine import MachineRepository
from services.auth.repositories.user import UserRepository
from services.auth.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserListItem,
    UserResponse,
)
from services.auth.services.auth import AuthService
from services.shared.database import get_session

router = APIRouter(tags=["auth"])


def get_auth_service(session: AsyncSession = Depends(get_session)) -> AuthService:
    repo = UserRepository(session)
    machine_repo = MachineRepository(session)
    return AuthService(repo, machine_repo)


@router.post("/register", response_model=UserResponse, status_code=201)
@limiter.limit("20/minute")
async def register(
    request: Request,
    req: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.register(req)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
async def login(
    request: Request,
    req: LoginRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.login(req)


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("20/minute")
async def refresh(
    request: Request,
    req: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
):
    return await service.refresh(req.refresh_token)


@router.get("/users", response_model=list[UserListItem])
async def list_users(
    session: AsyncSession = Depends(get_session),
):
    repo = UserRepository(session)
    users = await repo.list_active_users()
    return [{"username": u.username, "full_name": u.full_name} for u in users]


@router.get("/me")
async def me(
    current_user: dict = Depends(get_current_user_with_fingerprint),
):
    return current_user
