from datetime import datetime, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.auth import AccessRoleRule, AuthToken, BusinessElement, User
from app.services.authorization import ensure_admin

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not authenticated")

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
        jti = payload["jti"]
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")

    token = db.scalar(select(AuthToken).where(AuthToken.jti == jti))
    now = datetime.now(timezone.utc)
    if token is None or token.revoked_at is not None or token.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")

    user = db.scalar(
        select(User)
        .options(selectinload(User.roles))
        .where(User.id == user_id, User.is_active.is_(True))
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="inactive or missing user")
    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    ensure_admin(user)
    return user


class PermissionChecker:
    def __init__(self, permission_name: str):
        self.permission_name = permission_name

    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        try:
            element_slug, action = self.permission_name.split(":", 1)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        element = db.scalar(select(BusinessElement).where(BusinessElement.slug == element_slug))
        if element is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        permission_fields = {
            "read": ("read_permission", "read_all_permission"),
            "create": ("create_permission",),
            "update": ("update_permission", "update_all_permission"),
            "delete": ("delete_permission", "delete_all_permission"),
        }
        fields = permission_fields.get(action)
        if fields is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        role_ids = [role.id for role in current_user.roles]
        if not role_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        rules = db.scalars(
            select(AccessRoleRule).where(
                AccessRoleRule.element_id == element.id,
                AccessRoleRule.role_id.in_(role_ids),
            )
        ).all()

        if not any(any(getattr(rule, field) for field in fields) for rule in rules):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

        return current_user
