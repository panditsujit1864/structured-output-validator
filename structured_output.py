"""
Structured AI Output Validator
A standard-library Python example of JSON schema validation and retry/repair.
"""
import json
from typing import Any, Callable

SCHEMA = {
    "type": "object",
    "required": ["category", "priority", "summary", "needs_human"],
    "additionalProperties": False,
    "properties": {
        "category": {"type": "string", "enum": ["billing", "technical", "account", "general"]},
        "priority": {"type": "string", "enum": ["low", "medium", "high"]},
        "summary": {"type": "string", "minLength": 5, "maxLength": 200},
        "needs_human": {"type": "boolean"}
    }
}

class StructuredOutputError(Exception):
    """Raised when valid structured output cannot be obtained."""

def validate_ticket(data: Any) -> list[str]:
    errors = []
    if not isinstance(data, dict):
        return ["Output must be a JSON object."]

    for field in SCHEMA["required"]:
        if field not in data:
            errors.append(f"Missing required field: '{field}'.")
    for field in sorted(set(data) - set(SCHEMA["properties"])):
        errors.append(f"Unexpected field: '{field}'.")

    if "category" in data:
        v = data["category"]
        if not isinstance(v, str):
            errors.append("'category' must be a string.")
        elif v not in SCHEMA["properties"]["category"]["enum"]:
            errors.append("'category' must be billing, technical, account, or general.")

    if "priority" in data:
        v = data["priority"]
        if not isinstance(v, str):
            errors.append("'priority' must be a string.")
        elif v not in SCHEMA["properties"]["priority"]["enum"]:
            errors.append("'priority' must be low, medium, or high.")

    if "summary" in data:
        v = data["summary"]
        if not isinstance(v, str):
            errors.append("'summary' must be a string.")
        elif not 5 <= len(v) <= 200:
            errors.append("'summary' must contain between 5 and 200 characters.")

    if "needs_human" in data and not isinstance(data["needs_human"], bool):
        errors.append("'needs_human' must be a JSON boolean (true or false).")
    return errors

def parse_json_response(response: str) -> dict:
    try:
        value = json.loads(response)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("The JSON value must be an object.")
    return value

def initial_prompt(ticket: str) -> str:
    return f"""Convert this support ticket into one JSON object.
Required schema:
{json.dumps(SCHEMA, indent=2)}
Return JSON only. Include all required fields and no extra fields.
Use only allowed category and priority values. needs_human must be true or false.
Do not invent details.
Support ticket: {ticket}"""

def repair_prompt(ticket: str, previous: str, errors: list[str]) -> str:
    return f"""Repair the previous response to match this schema exactly:
{json.dumps(SCHEMA, indent=2)}
Validation errors:
{chr(10).join('- ' + e for e in errors)}
Original support ticket: {ticket}
Previous response: {previous}
Return only the corrected JSON object, without Markdown or explanation."""

def generate_structured_ticket(ticket: str, model_call: Callable[[str], str],
                               max_attempts: int = 3) -> dict:
    """Return validated data only; raise an error if all attempts fail."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")
    prompt = initial_prompt(ticket)
    last_response, errors = "", []

    for attempt in range(1, max_attempts + 1):
        try:
            last_response = model_call(prompt)
            data = parse_json_response(last_response)
            errors = validate_ticket(data)
            if not errors:
                return data
        except ValueError as exc:
            errors = [str(exc)]

        if attempt < max_attempts:
            prompt = repair_prompt(ticket, last_response, errors)

    raise StructuredOutputError(
        f"Could not obtain valid JSON after {max_attempts} attempts: {'; '.join(errors)}"
    )

def fake_model_call_factory(responses):
    """Create a test model function using predefined responses."""
    queue = list(responses)
    def fake_model_call(prompt):
        if not queue:
            raise RuntimeError("No demo responses left.")
        return queue.pop(0)
    return fake_model_call

def run_demo():
    valid = json.dumps({
        "category": "technical", "priority": "high",
        "summary": "Customer cannot sign in to the application.",
        "needs_human": True
    })
    invalid = json.dumps({
        "category": "urgent", "priority": "high",
        "summary": "Login is broken.", "needs_human": "yes",
        "extra": "not allowed"
    })

    print("CASE 1: Valid output is accepted")
    result = generate_structured_ticket(
        "I cannot sign in to the application.",
        fake_model_call_factory([valid])
    )
    print(json.dumps(result, indent=2))
    print("Validation: PASSED\\n")

    print("CASE 2: Invalid output is rejected")
    errors = validate_ticket(parse_json_response(invalid))
    print("Validation: FAILED (as expected)")
    for error in errors:
        print("-", error)
    print()

    print("CASE 3: Invalid first response is repaired")
    result = generate_structured_ticket(
        "I cannot sign in to the application.",
        fake_model_call_factory([invalid, valid]),
        max_attempts=2
    )
    print(json.dumps(result, indent=2))
    print("Validation after repair: PASSED")

if __name__ == "__main__":
    run_demo()
