
import pytest

from app.core.execution_engine import (
    ExecutionEngine,
    ToolExecutionError,
    calculate,
)


def test_calculator():
    assert calculate("(12 + 8) * 3 / 2") == 30


def test_calculator_rejects_python_code():
    with pytest.raises(ToolExecutionError):
        calculate("__import__('os').system('echo unsafe')")


def test_calculator_division_by_zero():
    with pytest.raises(ToolExecutionError):
        calculate("10 / 0")


def test_text_stats():
    result = ExecutionEngine().execute(
        "text_stats",
        {"text": "NOVA AI\nDigital Workforce"}
    )

    assert result["result"] == {
        "characters": 25,
        "words": 4,
        "lines": 2,
    }


def test_json_validation():
    result = ExecutionEngine().execute(
        "validate_json",
        {"json_text": '{"ready": true}'}
    )

    assert result["result"] == {
        "valid": True,
        "type": "object",
    }


def test_unknown_tool_rejected():
    with pytest.raises(ToolExecutionError):
        ExecutionEngine().execute(
            "shell",
            {"command": "whoami"}
        )


def test_extra_arguments_rejected():
    with pytest.raises(ToolExecutionError):
        ExecutionEngine().execute(
            "calculator",
            {"expression": "1+1", "unsafe": True}
        )
      
