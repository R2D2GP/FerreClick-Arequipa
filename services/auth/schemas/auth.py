from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    fingerprint_hash: str = ""
    fingerprint_mac: str = ""
    fingerprint_disk: str = ""
    fingerprint_board: str = ""


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=200)
    email: EmailStr | None = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    username: str
    full_name: str
    email: str | None
    role: str | None

    model_config = {"from_attributes": True}


class RefreshRequest(BaseModel):
    refresh_token: str


class UserListItem(BaseModel):
    username: str
    full_name: str

    model_config = {"from_attributes": True}
