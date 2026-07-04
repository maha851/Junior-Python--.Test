from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import PermissionChecker, get_current_admin
from app.db.session import get_db
from app.models.auth import AccessRoleRule, BusinessElement, Role, User
from app.schemas.auth import (
    BusinessElementCreate,
    BusinessElementRead,
    BusinessElementUpdate,
    RoleCreate,
    RoleRead,
    RoleUpdate,
    RuleCreate,
    RuleRead,
    RuleUpdate,
    UserRoleAssign,
)

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_current_admin)])


@router.get(
    "/roles",
    response_model=list[RoleRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
def list_roles(db: Session = Depends(get_db)) -> list[Role]:
    return list(db.scalars(select(Role).order_by(Role.id)))


@router.post(
    "/roles",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
def create_role(payload: RoleCreate, db: Session = Depends(get_db)) -> Role:
    role = Role(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


@router.patch(
    "/roles/{role_id}",
    response_model=RoleRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
def update_role(role_id: int, payload: RoleUpdate, db: Session = Depends(get_db)) -> Role:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="role not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(role, field, value)
    db.commit()
    db.refresh(role)
    return role


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
def delete_role(role_id: int, db: Session = Depends(get_db)) -> None:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="role not found")
    db.delete(role)
    db.commit()


@router.get(
    "/elements",
    response_model=list[BusinessElementRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
def list_elements(db: Session = Depends(get_db)) -> list[BusinessElement]:
    return list(db.scalars(select(BusinessElement).order_by(BusinessElement.id)))


@router.post(
    "/elements",
    response_model=BusinessElementRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
def create_element(payload: BusinessElementCreate, db: Session = Depends(get_db)) -> BusinessElement:
    element = BusinessElement(**payload.model_dump())
    db.add(element)
    db.commit()
    db.refresh(element)
    return element


@router.patch(
    "/elements/{element_id}",
    response_model=BusinessElementRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
def update_element(
    element_id: int, payload: BusinessElementUpdate, db: Session = Depends(get_db)
) -> BusinessElement:
    element = db.get(BusinessElement, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="element not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(element, field, value)
    db.commit()
    db.refresh(element)
    return element


@router.delete(
    "/elements/{element_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
def delete_element(element_id: int, db: Session = Depends(get_db)) -> None:
    element = db.get(BusinessElement, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="element not found")
    db.delete(element)
    db.commit()


@router.get(
    "/rules",
    response_model=list[RuleRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
def list_rules(db: Session = Depends(get_db)) -> list[AccessRoleRule]:
    return list(db.scalars(select(AccessRoleRule).order_by(AccessRoleRule.id)))


@router.post(
    "/rules",
    response_model=RuleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
def create_rule(payload: RuleCreate, db: Session = Depends(get_db)) -> AccessRoleRule:
    rule = AccessRoleRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch(
    "/rules/{rule_id}",
    response_model=RuleRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
def update_rule(rule_id: int, payload: RuleUpdate, db: Session = Depends(get_db)) -> AccessRoleRule:
    rule = db.get(AccessRoleRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="rule not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
def delete_rule(rule_id: int, db: Session = Depends(get_db)) -> None:
    rule = db.get(AccessRoleRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="rule not found")
    db.delete(rule)
    db.commit()


@router.post(
    "/users/{user_id}/roles",
    response_model=list[RoleRead],
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
def assign_role(user_id: int, payload: UserRoleAssign, db: Session = Depends(get_db)) -> list[Role]:
    user = db.get(User, user_id)
    role = db.get(Role, payload.role_id)
    if user is None or role is None:
        raise HTTPException(status_code=404, detail="user or role not found")
    if role not in user.roles:
        user.roles.append(role)
        db.commit()
        db.refresh(user)
    return user.roles


@router.delete(
    "/users/{user_id}/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
def revoke_role(user_id: int, role_id: int, db: Session = Depends(get_db)) -> None:
    user = db.get(User, user_id)
    role = db.get(Role, role_id)
    if user is None or role is None:
        raise HTTPException(status_code=404, detail="user or role not found")
    if role in user.roles:
        user.roles.remove(role)
        db.commit()
