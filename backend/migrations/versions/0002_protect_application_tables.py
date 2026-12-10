"""Keep application tables outside PostgREST access on hosted PostgreSQL."""
from alembic import op
from alembic import context
from sqlalchemy import text

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = (
    "alembic_version", "auth_sessions", "chat_messages", "chat_sessions", "comparisons",
    "deal_assessments", "market_dataset_metadata", "model_metadata", "predictions",
    "saved_vehicles", "user_preferences", "users", "vehicles",
)


def upgrade():
    if context.get_context().dialect.name != "postgresql":
        return
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(text(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC"))
    # Supabase can grant new public tables to its API roles by default. Those
    # roles do not exist in ordinary local PostgreSQL installations.
    for role in ("anon", "authenticated", "service_role"):
        op.execute(text(f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN
                    REVOKE ALL PRIVILEGES ON TABLE {', '.join(TABLES)} FROM {role};
                END IF;
            END $$;
        """))


def downgrade():
    if context.get_context().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
