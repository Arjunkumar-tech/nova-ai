
import pytest

from app.core.usage_monitor import UsageMonitor


def test_records_successful_usage():
    monitor = UsageMonitor()

    monitor.record_success(
        "user_1",
        "general_assistant",
        100,
        250
    )

    summary = monitor.get_summary("user_1")

    assert summary["total_tasks"] == 1
    assert summary["successful_tasks"] == 1
    assert summary["input_characters"] == 100
    assert summary["output_characters"] == 250
    assert summary["agents"]["general_assistant"] == 1


def test_keeps_users_isolated():
    monitor = UsageMonitor()

    monitor.record_success("user_1", "general_assistant", 10, 20)
    monitor.record_success("user_2", "general_assistant", 30, 40)

    assert monitor.get_summary("user_1")["input_characters"] == 10
    assert monitor.get_summary("user_2")["input_characters"] == 30


def test_tracks_multiple_agents():
    monitor = UsageMonitor()

    monitor.record_success("user_1", "general_assistant", 10, 20)
    monitor.record_success("user_1", "general_assistant", 5, 15)
    monitor.record_success("user_1", "research_agent", 8, 25)

    summary = monitor.get_summary("user_1")

    assert summary["total_tasks"] == 3
    assert summary["agents"]["general_assistant"] == 2
    assert summary["agents"]["research_agent"] == 1


def test_reset_clears_user_usage():
    monitor = UsageMonitor()

    monitor.record_success("user_1", "general_assistant", 10, 20)
    monitor.reset("user_1")

    assert monitor.get_summary("user_1")["total_tasks"] == 0


def test_rejects_invalid_character_count():
    monitor = UsageMonitor()

    with pytest.raises(ValueError):
        monitor.record_success(
            "user_1",
            "general_assistant",
            -1,
            20
        )


def test_rejects_invalid_user():
    monitor = UsageMonitor()

    with pytest.raises(ValueError):
        monitor.get_summary("")
      
