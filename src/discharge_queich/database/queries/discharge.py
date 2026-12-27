from dataclasses import dataclass
from datetime import datetime
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from discharge_queich.database.models import Discharge
from discharge_queich.utils.logger import logger


@dataclass
class IngestionResult:
    inserted: int = 0

    @property
    def changed(self) -> bool:
        return self.inserted > 0


class DischargeRecord(TypedDict):
    timestamp: datetime
    discharge: float


def get_last_timestamp(session: Session) -> datetime | None:
    stmt = select(Discharge.timestamp).order_by(Discharge.timestamp.desc()).limit(1)

    return session.scalar(stmt)


def write_to_db(session: Session, records: list[DischargeRecord]) -> IngestionResult:

    stmt = insert(Discharge).values(records)

    stmt = stmt.on_conflict_do_update(
        index_elements=[Discharge.timestamp],
        set_={Discharge.discharge: stmt.excluded.discharge},
    )

    result = session.execute(stmt)

    logger.info("[DISCHARGE] Inserted %s rows.", result.rowcount)

    return IngestionResult(inserted=result.rowcount or 0)
