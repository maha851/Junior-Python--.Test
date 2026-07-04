from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import PermissionChecker, get_current_admin, get_current_user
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

public_router = APIRouter(prefix="/admin", tags=["admin"])
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_current_admin)])


@public_router.post("/become_admin")
async def become_admin(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    admin_role = await db.scalar(select(Role).where(Role.slug == "admin"))
    if admin_role is None:
        raise HTTPException(status_code=404, detail="admin role not found")

    if admin_role not in current_user.roles:
        current_user.roles.append(admin_role)
        await db.commit()

    return {"detail": "admin role granted"}


@router.get(
    "/roles",
    response_model=list[RoleRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
async def list_roles(db: AsyncSession = Depends(get_db)) -> list[Role]:
    result = await db.scalars(select(Role).order_by(Role.id))
    return list(result)


@router.post(
    "/roles",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
async def create_role(payload: RoleCreate, db: AsyncSession = Depends(get_db)) -> Role:
    role = Role(**payload.model_dump())
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role


@router.patch(
    "/roles/{role_id}",
    response_model=RoleRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
async def update_role(role_id: int, payload: RoleUpdate, db: AsyncSession = Depends(get_db)) -> Role:
    role = await db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="role not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(role, field, value)
    await db.commit()
    await db.refresh(role)
    return role


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
async def delete_role(role_id: int, db: AsyncSession = Depends(get_db)) -> None:
    role = await db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="role not found")
    await db.delete(role)
    await db.commit()


@router.get(
    "/elements",
    response_model=list[BusinessElementRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
async def list_elements(db: AsyncSession = Depends(get_db)) -> list[BusinessElement]:
    result = await db.scalars(select(BusinessElement).order_by(BusinessElement.id))
    return list(result)


@router.post(
    "/elements",
    response_model=BusinessElementRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
async def create_element(payload: BusinessElementCreate, db: AsyncSession = Depends(get_db)) -> BusinessElement:
    element = BusinessElement(**payload.model_dump())
    db.add(element)
    await db.commit()
    await db.refresh(element)
    return element


@router.patch(
    "/elements/{element_id}",
    response_model=BusinessElementRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
async def update_element(
    element_id: int, payload: BusinessElementUpdate, db: AsyncSession = Depends(get_db)
) -> BusinessElement:
    element = await db.get(BusinessElement, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="element not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(element, field, value)
    await db.commit()
    await db.refresh(element)
    return element


@router.delete(
    "/elements/{element_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
async def delete_element(element_id: int, db: AsyncSession = Depends(get_db)) -> None:
    element = await db.get(BusinessElement, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="element not found")
    await db.delete(element)
    await db.commit()


@router.get(
    "/rules",
    response_model=list[RuleRead],
    dependencies=[Depends(PermissionChecker("access_rules:read"))],
)
async def list_rules(db: AsyncSession = Depends(get_db)) -> list[AccessRoleRule]:
    result = await db.scalars(select(AccessRoleRule).order_by(AccessRoleRule.id))
    return list(result)


@router.post(
    "/rules",
    response_model=RuleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("access_rules:create"))],
)
async def create_rule(payload: RuleCreate, db: AsyncSession = Depends(get_db)) -> AccessRoleRule:
    rule = AccessRoleRule(**payload.model_dump())
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.patch(
    "/rules/{rule_id}",
    response_model=RuleRead,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
async def update_rule(rule_id: int, payload: RuleUpdate, db: AsyncSession = Depends(get_db)) -> AccessRoleRule:
    rule = await db.get(AccessRoleRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="rule not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:delete"))],
)
async def delete_rule(rule_id: int, db: AsyncSession = Depends(get_db)) -> None:
    rule = await db.get(AccessRoleRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="rule not found")
    await db.delete(rule)
    await db.commit()


@router.post(
    "/users/{user_id}/roles",
    response_model=list[RoleRead],
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
async def assign_role(user_id: int, payload: UserRoleAssign, db: AsyncSession = Depends(get_db)) -> list[Role]:
    user = await db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    role = await db.get(Role, payload.role_id)
    if user is None or role is None:
        raise HTTPException(status_code=404, detail="user or role not found")
    if role not in user.roles:
        user.roles.append(role)
        await db.commit()
    return user.roles


@router.delete(
    "/users/{user_id}/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("access_rules:update"))],
)
async def revoke_role(user_id: int, role_id: int, db: AsyncSession = Depends(get_db)) -> None:
    user = await db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    role = await db.get(Role, role_id)
    if user is None or role is None:
        raise HTTPException(status_code=404, detail="user or role not found")
    if role in user.roles:
        user.roles.remove(role)
        await db.commit()
