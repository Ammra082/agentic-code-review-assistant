"""Create all database tables on startup."""
from __future__ import annotations

from app.db.models import Base
from app.db.session import engine
from app.utils.logging import get_logger

logger = get_logger(__name__)


def init_db() -> None:
    """Create all tables that do not yet exist. Safe to call repeatedly."""
    logger.info("Initializing database schema...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema ready.")
