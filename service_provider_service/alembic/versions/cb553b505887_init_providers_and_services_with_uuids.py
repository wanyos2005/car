"""init providers and services with UUIDs

Revision ID: cb553b505887
Revises: 
Create Date: 2025-09-16 22:01:59.967595

"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy.engine import Connection

# revision identifiers, used by Alembic.
revision: str = "cb553b505887"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # import models here so Base.metadata is populated
    from app.models.provider import Provider, Service
    from app.core.db import Base

    bind: Connection = op.get_bind()
    Base.metadata.create_all(bind=bind, tables=[Provider.__table__, Service.__table__])


def downgrade() -> None:
    from app.models.provider import Provider, Service
    from app.core.db import Base

    bind: Connection = op.get_bind()
    Base.metadata.drop_all(bind=bind, tables=[Provider.__table__, Service.__table__])
