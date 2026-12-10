from alembic import context

from app.config import settings
from app.database import Base, make_database

config = settings()
url = config.database_url
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)


def migrate():
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=Base.metadata, literal_binds=True,
                          dialect_opts={"paramstyle": "named"}, transactional_ddl=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    def apply(connection):
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()

    existing = context.config.attributes.get("connection")
    if existing is not None:
        apply(existing)
        return
    engine, _ = make_database(url)
    with engine.connect() as connection:
        apply(connection)
    engine.dispose()


migrate()
