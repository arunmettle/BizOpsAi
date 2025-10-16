from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name if bind is not None else ""
    json_empty = sa.text("'{}'::json") if dialect == "postgresql" else sa.text("'{}'")

    op.create_table(
        "tenants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("org_name", sa.String(length=200), nullable=False),
        sa.Column("plan", sa.String(length=50), nullable=False, server_default="free"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False, server_default="member"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.UniqueConstraint("tenant_id", "email", name="uq_user_tenant_email"),
    )

    op.create_table(
        "connections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("scopes", sa.String(length=400), nullable=False, server_default=""),
        sa.Column("access_token_enc", sa.String(length=2048), nullable=False),
        sa.Column("refresh_token_enc", sa.String(length=2048)),
        sa.Column("expires_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.UniqueConstraint("tenant_id", "provider", name="uq_conn_tenant_provider"),
    )

    op.create_table(
        "kpi_weekly",
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("revenue", sa.Float(), nullable=False, server_default="0"),
        sa.Column("refunds", sa.Float(), nullable=False, server_default="0"),
        sa.Column("net", sa.Float(), nullable=False, server_default="0"),
        sa.Column("top_sku_json", sa.JSON(), nullable=False, server_default=json_empty),
        sa.Column("cash_in_json", sa.JSON(), nullable=False, server_default=json_empty),
        sa.Column("notes", sa.String(length=500)),
        sa.PrimaryKeyConstraint("tenant_id", "week_start"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
    )

    op.create_table(
        "ar_aging",
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("bucket_0_30", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bucket_31_60", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bucket_61_90", sa.Float(), nullable=False, server_default="0"),
        sa.Column("bucket_90_plus", sa.Float(), nullable=False, server_default="0"),
        sa.Column("details_json", sa.JSON(), nullable=False, server_default=json_empty),
        sa.PrimaryKeyConstraint("tenant_id", "as_of_date"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
    )

    op.create_table(
        "tasks",
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("external_system", sa.String(length=50), nullable=False),
        sa.Column("external_id", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="open"),
        sa.Column("due_date", sa.Date()),
        sa.PrimaryKeyConstraint("tenant_id", "external_system", "external_id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer()),
        sa.Column("event", sa.String(length=100), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False, server_default=json_empty),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
    )


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("tasks")
    op.drop_table("ar_aging")
    op.drop_table("kpi_weekly")
    op.drop_table("connections")
    op.drop_table("users")
    op.drop_table("tenants")
