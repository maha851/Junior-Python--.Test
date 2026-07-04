from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import PermissionChecker, get_current_user
from app.db.session import get_db
from app.models.auth import User
from app.services.authorization import ensure_permission, has_rule_permission

router = APIRouter(prefix="/business", tags=["business"])

PRODUCTS = [
    {"id": 1, "name": "Laptop", "owner_id": 1},
    {"id": 2, "name": "Phone", "owner_id": 2},
]
ORDERS = [
    {"id": 1, "number": "ORD-001", "owner_id": 2},
    {"id": 2, "number": "ORD-002", "owner_id": 1},
]


class MockCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class MockUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


async def get_readable_objects(
    db: AsyncSession,
    current_user: User,
    element_slug: str,
    collection: list[dict],
) -> list[dict]:
    if await has_rule_permission(db, current_user, element_slug, "read_all_permission"):
        return collection
    if await has_rule_permission(db, current_user, element_slug, "read_permission"):
        return [item for item in collection if item["owner_id"] == current_user.id]
    raise HTTPException(status_code=403, detail="Forbidden")


def get_mock_object(collection: list[dict], item_id: int) -> dict:
    item = next((item for item in collection if item["id"] == item_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="object not found")
    return item


@router.get("/products", dependencies=[Depends(PermissionChecker("products:read"))])
async def list_products(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await get_readable_objects(db, current_user, "products", PRODUCTS)


@router.get("/products/{product_id}", dependencies=[Depends(PermissionChecker("products:read"))])
async def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = get_mock_object(PRODUCTS, product_id)
    await ensure_permission(db, current_user, "products", "read", owner_id=item["owner_id"])
    return item


@router.post(
    "/products",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("products:create"))],
)
async def create_product(
    payload: MockCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await ensure_permission(db, current_user, "products", "create")
    return {"id": 100, "name": payload.name, "owner_id": current_user.id}


@router.patch("/products/{product_id}", dependencies=[Depends(PermissionChecker("products:update"))])
async def update_product(
    product_id: int,
    payload: MockUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = get_mock_object(PRODUCTS, product_id)
    await ensure_permission(db, current_user, "products", "update", owner_id=item["owner_id"])
    return {**item, "name": payload.name}


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("products:delete"))],
)
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    item = get_mock_object(PRODUCTS, product_id)
    await ensure_permission(db, current_user, "products", "delete", owner_id=item["owner_id"])


@router.get("/orders", dependencies=[Depends(PermissionChecker("orders:read"))])
async def list_orders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    return await get_readable_objects(db, current_user, "orders", ORDERS)


@router.get("/orders/{order_id}", dependencies=[Depends(PermissionChecker("orders:read"))])
async def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = get_mock_object(ORDERS, order_id)
    await ensure_permission(db, current_user, "orders", "read", owner_id=item["owner_id"])
    return item


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(PermissionChecker("orders:create"))],
)
async def create_order(
    payload: MockCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await ensure_permission(db, current_user, "orders", "create")
    return {"id": 100, "number": payload.name, "owner_id": current_user.id}


@router.patch("/orders/{order_id}", dependencies=[Depends(PermissionChecker("orders:update"))])
async def update_order(
    order_id: int,
    payload: MockUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = get_mock_object(ORDERS, order_id)
    await ensure_permission(db, current_user, "orders", "update", owner_id=item["owner_id"])
    return {**item, "number": payload.name}


@router.delete(
    "/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(PermissionChecker("orders:delete"))],
)
async def delete_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    item = get_mock_object(ORDERS, order_id)
    await ensure_permission(db, current_user, "orders", "delete", owner_id=item["owner_id"])
