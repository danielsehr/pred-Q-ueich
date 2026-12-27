import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from discharge_queich.database.models import Discharge


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")

    Discharge.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    Discharge.metadata.drop_all(engine)
    engine.dispose()
