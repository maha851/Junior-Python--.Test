from datetime import datetime, timezone

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.auth import AccessRoleRule, AuthToken, BusinessElement, User
from app.services.authorization import ensure_admin

ACCESS_TOKEN_COOKIE_NAME = "access_token"


def get_token_from_request(request: Request) -> str:
    authorization = request.headers.get("Authorization")
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(status_code=401, detail="invalid token")
        return token

    token = request.cookies.get(ACCESS_TOKEN_COOKIE_NAME)
    if token is None:
        raise HTTPException(status_code=401, detail="not authenticated")
    return token


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    token_value = get_token_from_request(request)

    try:
        payload = decode_access_token(token_value)
        user_id = int(payload["sub"])
        jti = payload["jti"]
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="invalid token")

    token = await db.scalar(select(AuthToken).where(AuthToken.jti == jti))
    now = datetime.now(timezone.utc)
    if token is None or token.revoked_at is not None or token.expires_at <= now:
        raise HTTPException(status_code=401, detail="invalid token")

    user = await db.scalar(
        select(User)
        .options(selectinload(User.roles))
        .where(User.id == user_id, User.is_active.is_(True))
    )
    if user is None:
        raise HTTPException(status_code=401, detail="inactive or missing user")
    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    ensure_admin(user)
    return user


class PermissionChecker:
    def __init__(self, permission_name: str):
        self.permission_name = permission_name

    async def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        try:
            element_slug, action = self.permission_name.split(":", 1)
        except ValueError:
            raise HTTPException(status_code=403, detail="Forbidden")

        element = await db.scalar(select(BusinessElement).where(BusinessElement.slug == element_slug))
        if element is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        permission_fields = {
            "read": ("read_permission", "read_all_permission"),
            "create": ("create_permission",),
            "update": ("update_permission", "update_all_permission"),
            "delete": ("delete_permission", "delete_all_permission"),
        }
        fields = permission_fields.get(action)
        if fields is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        role_ids = [role.id for role in current_user.roles]
        if not role_ids:
            raise HTTPException(status_code=403, detail="Forbidden")

        result = await db.scalars(
            select(AccessRoleRule).where(
                AccessRoleRule.element_id == element.id,
                AccessRoleRule.role_id.in_(role_ids),
            )
        )
        rules = result.all()

        if not any(any(getattr(rule, field) for field in fields) for rule in rules):
            raise HTTPException(status_code=403, detail="Forbidden")

        return current_user
