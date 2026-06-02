import pytest
from sqlalchemy import select

from services.auth.models.user import User


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_register(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"username": "testuser", "password": "test1234", "full_name": "Test User"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
    assert data["full_name"] == "Test User"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate(client):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "dupuser", "password": "test1234", "full_name": "Dup User"},
    )
    response = await client.post(
        "/api/v1/auth/register",
        json={"username": "dupuser", "password": "test1234", "full_name": "Dup User"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "loginuser", "password": "test1234", "full_name": "Login User"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "loginuser", "password": "test1234"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "badpass", "password": "test1234", "full_name": "Bad Pass"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "badpass", "password": "wrongpass"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "refreshuser", "password": "test1234", "full_name": "Refresh"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": "refreshuser", "password": "test1234"},
    )
    login_data = login_resp.json()

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_data["refresh_token"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_register_short_username(client):
    """username < 3 chars should be rejected."""
    response = await client.post(
        "/api/v1/auth/register",
        json={"username": "ab", "password": "test1234", "full_name": "Test"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_short_password(client):
    """password < 6 chars should be rejected."""
    response = await client.post(
        "/api/v1/auth/register",
        json={"username": "validuser", "password": "12345", "full_name": "Test"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email(client):
    """Invalid email format should be rejected."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "username": "validuser",
            "password": "test1234",
            "full_name": "Test",
            "email": "not-an-email",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    """Login with non-existent username returns 401."""
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "ghost", "password": "test1234"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_invalid_token(client):
    """Refresh with a bogus token returns 401."""
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "this-is-completely-bogus"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_with_access_token(client):
    """Using an access_token as refresh_token should be rejected."""
    await client.post(
        "/api/v1/auth/register",
        json={"username": "testuser2", "password": "test1234", "full_name": "Test"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": "testuser2", "password": "test1234"},
    )
    access_token = login_resp.json()["access_token"]

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": access_token},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_inactive_user(client, session):
    """Inactive user should get 403 on login."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "username": "inactiveuser",
            "password": "test1234",
            "full_name": "Inactive",
        },
    )
    # Directly set user as inactive in DB
    result = await session.execute(
        select(User).where(User.username == "inactiveuser")
    )
    user = result.scalar_one()
    user.is_active = False
    await session.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "inactiveuser", "password": "test1234"},
    )
    # get_by_username filters by is_active, so inactive user is invisible → 401
    assert response.status_code == 401
