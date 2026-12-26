
"""Safe, allowlisted local execution tools for NOVA AI."""

import ast
import json
import operator


class ToolExecutionError(ValueError):
    pass


OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

UNARY = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _check_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ToolExecutionError("Only numeric values are allowed.")
    if abs(value) > 1e12:
        raise ToolExecutionError("Number exceeds allowed range.")
    return value


def _evaluate(node):
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)

    if isinstance(node, ast.Constant):
        return _check_number(node.value)

    if isinstance(node, ast.BinOp):
        operation = OPERATORS.get(type(node.op))
        if operation is None:
            raise ToolExecutionError("Unsupported operation.")

        left = _evaluate(node.left)
        right = _evaluate(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ToolExecutionError("Exponent too large.")

        try:
            return _check_number(operation(left, right))
        except (ArithmeticError, OverflowError) as exc:
            raise ToolExecutionError("Invalid calculation.") from exc

    if isinstance(node, ast.UnaryOp):
        operation = UNARY.get(type(node.op))
        if operation is None:
            raise ToolExecutionError("Unsupported unary operation.")
        return _check_number(operation(_evaluate(node.operand)))

    raise ToolExecutionError("Unsafe expression rejected.")


def calculate(expression):
    if not isinstance(expression, str) or not expression.strip():
        raise ToolExecutionError("Expression is required.")

    if len(expression) > 200:
        raise ToolExecutionError("Expression is too long.")

    try:
        tree = ast.parse(expression, mode="eval")
        result = _evaluate(tree)
    except (SyntaxError, ValueError) as exc:
        if isinstance(exc, ToolExecutionError):
            raise
        raise ToolExecutionError("Invalid expression.") from exc

    if isinstance(result, float) and result.is_integer():
        return int(result)

    return result


def text_stats(text):
    if not isinstance(text, str):
        raise ToolExecutionError("Text must be a string.")

    if len(text) > 12000:
        raise ToolExecutionError("Text is too long.")

    return {
        "characters": len(text),
        "words": len(text.split()),
        "lines": len(text.splitlines()) if text else 0,
    }


def validate_json(json_text):
    if not isinstance(json_text, str):
        raise ToolExecutionError("JSON text must be a string.")

    if len(json_text) > 12000:
        raise ToolExecutionError("JSON input is too long.")

    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise ToolExecutionError("Invalid JSON.") from exc

    if data is None:
        kind = "null"
    elif isinstance(data, bool):
        kind = "boolean"
    elif isinstance(data, dict):
        kind = "object"
    elif isinstance(data, list):
        kind = "array"
    elif isinstance(data, (int, float)):
        kind = "number"
    else:
        kind = "string"

    return {"valid": True, "type": kind}


class ExecutionEngine:

    def __init__(self):
        self.tools = {
            "calculator": ({"expression"}, calculate),
            "text_stats": ({"text"}, text_stats),
            "validate_json": ({"json_text"}, validate_json),
        }

    @property
    def available_tools(self):
        return sorted(self.tools.keys())

    def execute(self, tool_name, arguments):

        if not isinstance(tool_name, str) or tool_name not in self.tools:
            raise ToolExecutionError("Tool is not available.")

        if not isinstance(arguments, dict):
            raise ToolExecutionError("Arguments must be an object.")

        required, handler = self.tools[tool_name]

        if set(arguments.keys()) != required:
            raise ToolExecutionError("Invalid tool arguments.")

        result = handler(**arguments)

        return {
            "tool": tool_name,
            "status": "completed",
            "result": result,
        }
        
