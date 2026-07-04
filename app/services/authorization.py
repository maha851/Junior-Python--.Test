from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import AccessRoleRule, BusinessElement, User

OWN_ACTIONS = {
    "read": "read_permission",
    "update": "update_permission",
    "delete": "delete_permission",
}
ALL_ACTIONS = {
    "read": "read_all_permission",
    "update": "update_all_permission",
    "delete": "delete_all_permission",
}


def is_admin(user: User) -> bool:
    return any(role.slug == "admin" for role in user.roles)


def ensure_admin(user: User) -> None:
    if not is_admin(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin role required")


def has_rule_permission(
    db: Session,
    user: User,
    element_slug: str,
    permission_field: str,
) -> bool:
    if is_admin(user):
        return True

    element = db.scalar(select(BusinessElement).where(BusinessElement.slug == element_slug))
    if element is None:
        return False

    role_ids = [role.id for role in user.roles]
    if not role_ids:
        return False

    rules = db.scalars(
        select(AccessRoleRule).where(
            AccessRoleRule.element_id == element.id,
            AccessRoleRule.role_id.in_(role_ids),
        )
    ).all()

    return any(getattr(rule, permission_field) for rule in rules)


def ensure_permission(
    db: Session,
    user: User,
    element_slug: str,
    action: str,
    owner_id: int | None = None,
) -> None:
    if is_admin(user):
        return

    element = db.scalar(select(BusinessElement).where(BusinessElement.slug == element_slug))
    if element is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="business element not found")

    role_ids = [role.id for role in user.roles]
    if not role_ids:
        raise HTTPException(status_code=403, detail="Forbidden")

    rules = db.scalars(
        select(AccessRoleRule).where(
            AccessRoleRule.element_id == element.id,
            AccessRoleRule.role_id.in_(role_ids),
        )
    ).all()

    if action == "create" and any(rule.create_permission for rule in rules):
        return

    if action in OWN_ACTIONS:
        all_field = ALL_ACTIONS[action]
        own_field = OWN_ACTIONS[action]
        if any(getattr(rule, all_field) for rule in rules):
            return
        if owner_id == user.id and any(getattr(rule, own_field) for rule in rules):
            return

    raise HTTPException(status_code=403, detail="Forbidden")
