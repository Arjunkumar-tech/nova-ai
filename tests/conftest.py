import pytest

from app import create_app
from app.config import Config


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    DEBUG = False

    AI_BASE_URL = "https://provider.example/v1"
    AI_API_KEY = "test-key"
    AI_MODEL = "test-model"

    AI_TIMEOUT_SECONDS = 2
    AI_MAX_OUTPUT_TOKENS = 100

    NOVA_INTERNAL_API_KEY = "test-internal-key"

    # Isolated in-memory database for automated tests
    DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture
def app():
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()
