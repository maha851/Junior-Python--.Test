from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.auth import AccessRoleRule, BusinessElement, Role, User


async def seed_demo_data(db: AsyncSession) -> None:
    if await db.scalar(select(Role).where(Role.slug == "admin")):
        return

    admin = Role(slug="admin", name="Administrator")
    manager = Role(slug="manager", name="Manager")
    user_role = Role(slug="user", name="User")
    db.add_all([admin, manager, user_role])

    products = BusinessElement(slug="products", name="Products", description="Mock product catalog")
    orders = BusinessElement(slug="orders", name="Orders", description="Mock customer orders")
    access_rules = BusinessElement(slug="access_rules", name="Access rules", description="RBAC management")
    db.add_all([products, orders, access_rules])
    await db.flush()

    for role in (admin,):
        for element in (products, orders, access_rules):
            db.add(
                AccessRoleRule(
                    role_id=role.id,
                    element_id=element.id,
                    read_permission=True,
                    read_all_permission=True,
                    create_permission=True,
                    update_permission=True,
                    update_all_permission=True,
                    delete_permission=True,
                    delete_all_permission=True,
                )
            )

    db.add_all(
        [
            AccessRoleRule(
                role_id=manager.id,
                element_id=products.id,
                read_permission=True,
                read_all_permission=True,
                create_permission=True,
                update_permission=True,
                update_all_permission=True,
                delete_permission=True,
            ),
            AccessRoleRule(
                role_id=manager.id,
                element_id=orders.id,
                read_permission=True,
                read_all_permission=True,
                update_permission=True,
            ),
            AccessRoleRule(
                role_id=user_role.id,
                element_id=products.id,
                read_permission=True,
                read_all_permission=True,
            ),
            AccessRoleRule(
                role_id=user_role.id,
                element_id=orders.id,
                read_permission=True,
                create_permission=True,
                update_permission=True,
                delete_permission=True,
            ),
        ]
    )

    admin_user = User(
        email="admin@example.com",
        last_name="Admin",
        first_name="System",
        middle_name=None,
        hashed_password=get_password_hash("admin12345"),
        roles=[admin],
    )
    manager_user = User(
        email="manager@example.com",
        last_name="Manager",
        first_name="Demo",
        middle_name=None,
        hashed_password=get_password_hash("manager12345"),
        roles=[manager],
    )
    demo_user = User(
        email="user@example.com",
        last_name="User",
        first_name="Demo",
        middle_name=None,
        hashed_password=get_password_hash("user12345"),
        roles=[user_role],
    )
    db.add_all([admin_user, manager_user, demo_user])
    await db.commit()
