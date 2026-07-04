from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import bearer_scheme, get_current_user
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.auth import AuthToken, Role, User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserRead, UserUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    exists = db.scalar(select(User).where(User.email == payload.email))
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email already registered")

    user_role = db.scalar(select(Role).where(Role.slug == "user"))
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
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(
        select(User).options(selectinload(User.roles)).where(User.email == payload.email)
    )
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="account is deactivated")

    token, jti, expires_at = create_access_token(user.id)
    db.add(AuthToken(jti=jti, user_id=user.id, expires_at=expires_at))
    db.commit()
    return TokenResponse(access_token=token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    credentials=Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    token = credentials.credentials
    from app.core.security import decode_access_token

    payload = decode_access_token(token)
    auth_token = db.scalar(select(AuthToken).where(AuthToken.jti == payload["jti"]))
    if auth_token:
        auth_token.revoked_at = datetime.now(timezone.utc)
        db.commit()


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserRead)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    data = payload.model_dump(exclude_unset=True)
    if "email" in data:
        exists = db.scalar(select(User).where(User.email == data["email"], User.id != current_user.id))
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email already registered")
    for field, value in data.items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    current_user.is_active = False
    db.execute(
        select(AuthToken).where(AuthToken.user_id == current_user.id, AuthToken.revoked_at.is_(None))
    )
    for token in current_user.tokens:
        if token.revoked_at is None:
            token.revoked_at = datetime.now(timezone.utc)
    db.commit()
