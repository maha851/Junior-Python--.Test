from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import ACCESS_TOKEN_COOKIE_NAME, get_current_user, get_token_from_request
from app.core.config import settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.auth import AuthToken, Role, User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserRead, UserUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> User:
    exists = await db.scalar(select(User).where(User.email == payload.email))
    if exists:
        raise HTTPException(status_code=409, detail="email already registered")

    user_role = await db.scalar(select(Role).where(Role.slug == "user"))
    user = User(
        email=str(payload.email),
        last_name=payload.last_name,
        first_name=payload.first_name,
        middle_name=payload.middle_name,
        hashed_password=get_password_hash(payload.password),
    )
    if user_role:
        user.roles.append(user_role)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user = await db.scalar(
        select(User).options(selectinload(User.roles)).where(User.email == payload.email)
    )
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Аккаунт деактивирован")

    token, jti, expires_at = create_access_token(user.id)
    db.add(AuthToken(jti=jti, user_id=user.id, expires_at=expires_at))
    await db.commit()
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return TokenResponse(access_token=token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    token = get_token_from_request(request)
    from app.core.security import decode_access_token

    payload = decode_access_token(token)
    auth_token = await db.scalar(select(AuthToken).where(AuthToken.jti == payload["jti"]))
    if auth_token:
        auth_token.revoked_at = datetime.now(timezone.utc)
        await db.commit()
    response.delete_cookie(key=ACCESS_TOKEN_COOKIE_NAME)


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserRead)
async def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    data = payload.model_dump(exclude_unset=True)
    if "email" in data:
        exists = await db.scalar(select(User).where(User.email == data["email"], User.id != current_user.id))
        if exists:
            raise HTTPException(status_code=409, detail="email already registered")
    for field, value in data.items():
        setattr(current_user, field, value)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    current_user.is_active = False
    result = await db.scalars(
        select(AuthToken).where(AuthToken.user_id == current_user.id, AuthToken.revoked_at.is_(None))
    )
    for token in result.all():
        token.revoked_at = datetime.now(timezone.utc)
    await db.commit()
    response.delete_cookie(key=ACCESS_TOKEN_COOKIE_NAME)
