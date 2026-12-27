from alembic import context
from database import Base, engine_admin
import models
target_metadata = Base.metadata
with engine_admin.connect() as c:
    context.configure(connection=c, target_metadata=target_metadata)
    with context.begin_transaction(): context.run_migrations()
