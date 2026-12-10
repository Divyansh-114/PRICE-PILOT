import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

BASE = Path(__file__).resolve().parents[2]
VEHICLE = dict(model="Creta", vehicle_age=4, km_driven=52000, mileage=17.1, engine=1497,
               max_power=113.4, seats=5, seller_type="Individual", fuel_type="Petrol",
               transmission_type="Automatic")


@pytest.fixture(scope="session")
def shared_client(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "test.sqlite3"
    database_url = os.environ.get("PILOT_TEST_DATABASE_URL", f"sqlite:///{path.as_posix()}")
    app = create_app(Settings(database_url=database_url, rate_limit_enabled=False,
                              assets_dir=BASE / "original_ml", _env_file=None))
    with TestClient(app, raise_server_exceptions=True) as client:
        yield client


@pytest.fixture
def client(shared_client):
    shared_client.cookies.clear()
    yield shared_client
    shared_client.cookies.clear()


@pytest.fixture
def real_price(client):
    if not (BASE / "original_ml" / "random_forest_model.pkl").exists():
        pytest.skip("Private original ML artifacts are not present.")
    provider = client.app.state.price
    assert provider.model is not None
    return provider
