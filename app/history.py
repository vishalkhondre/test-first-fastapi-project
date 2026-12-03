import logging

from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models import Evaluation

logger = logging.getLogger(__name__)


async def record_evaluation(flag_key: str | None, enabled: bool, reason: str) -> None:
    try:
        async with db.SessionFactory() as session:
            session.add(Evaluation(flag_key=flag_key, enabled=enabled, reason=reason))
            await session.commit()
    except SQLAlchemyError:
        logger.warning("Could not record evaluation")
