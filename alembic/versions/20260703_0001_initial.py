"""initial auth and authorization schema

Revision ID: 20260703_0001
Revises:
Create Date: 2026-07-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260703_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True, index=True),
        sa.Column("last_name", sa.String(length=120), nullable=False),
        sa.Column("first_name", sa.String(length=120), nullable=False),
        sa.Column("middle_name", sa.String(length=120), nullable=True),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=50), nullable=False, unique=True, index=True),
        sa.Column("name", sa.String(length=120), nullable=False),
    )
    op.create_table(
        "business_elements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=80), nullable=False, unique=True, index=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
    )
    op.create_table(
        "auth_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("jti", sa.String(length=64), nullable=False, unique=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "access_role_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("element_id", sa.Integer(), sa.ForeignKey("business_elements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("read_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("read_all_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("create_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("update_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("update_all_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("delete_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("delete_all_permission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("role_id", "element_id", name="uq_role_element_rule"),
    )


def downgrade() -> None:
    op.drop_table("access_role_rules")
    op.drop_table("user_roles")
    op.drop_table("auth_tokens")
    op.drop_table("business_elements")
    op.drop_table("roles")
    op.drop_table("users")
