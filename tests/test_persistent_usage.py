
import pytest

from app.core.database import Base, create_database
from app.core import usage_models
from app.core.usage_monitor import UsageMonitor


@pytest.fixture
def persistent_usage():
    engine, session_factory = create_database(
        "sqlite:///:memory:"
    )

    Base.metadata.create_all(engine)

    monitor = UsageMonitor(
        session_factory=session_factory
    )

    yield monitor, session_factory

    engine.dispose()


def test_usage_survives_monitor_recreation(persistent_usage):
    monitor, session_factory = persistent_usage

    monitor.record_success(
        "user_1",
        "general_assistant",
        100,
        250
    )

    new_monitor = UsageMonitor(
        session_factory=session_factory
    )

    summary = new_monitor.get_summary("user_1")

    assert summary["total_tasks"] == 1
    assert summary["successful_tasks"] == 1
    assert summary["input_characters"] == 100
    assert summary["output_characters"] == 250
    assert summary["agents"]["general_assistant"] == 1


def test_persistent_usage_isolated_between_users(persistent_usage):
    monitor, session_factory = persistent_usage

    monitor.record_success("user_1", "general_assistant", 10, 20)
    monitor.record_success("user_2", "research_agent", 30, 40)

    assert monitor.get_summary("user_1")["input_characters"] == 10
    assert monitor.get_summary("user_2")["input_characters"] == 30


def test_persistent_usage_reset(persistent_usage):
    monitor, session_factory = persistent_usage

    monitor.record_success(
        "user_1",
        "general_assistant",
        10,
        20
    )

    monitor.reset("user_1")

    assert monitor.get_summary("user_1")["total_tasks"] == 0
  
