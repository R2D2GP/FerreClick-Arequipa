from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from services.auth.repositories.machine import MachineRepository
from services.shared.database import get_session
from services.shared.security import decode_token

security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return payload


def require_role(*roles: str):
    def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role")
        if user_role not in roles:
            raise HTTPException(status_code=403, detail="Sin permisos para esta acción")
        return current_user
    return role_checker


async def get_current_user_with_fingerprint(
    request: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    fingerprint = request.headers.get("X-Machine-Fingerprint", "")
    if not fingerprint:
        raise HTTPException(status_code=400, detail="Header X-Machine-Fingerprint requerido")
    repo = MachineRepository(session)
    machine = await repo.get_by_hash(fingerprint)
    if not machine:
        raise HTTPException(
            status_code=403,
            detail="Esta máquina no está registrada. Inicie sesión desde una máquina autorizada.",
        )
    if str(machine.user_id) != current_user.get("sub"):
        raise HTTPException(
            status_code=403,
            detail="El fingerprint de la máquina no coincide con el usuario del token",
        )
    return current_user
