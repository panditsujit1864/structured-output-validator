# Structured AI Output Validator

## Overview
This Python project makes AI-generated JSON safer to use in an application. It uses a support-ticket example with four required fields.

- `category`: billing, technical, account, or general
- `priority`: low, medium, or high
- `summary`: a string between 5 and 200 characters
- `needs_human`: a JSON boolean (`true` or `false`)

## Requirements
Python 3.9 or newer. No third-party packages are required.

## Run
Open a terminal in this folder and execute:

```bash
python structured_output.py
```

## What the program demonstrates
1. Valid JSON is accepted.
2. Invalid values, missing fields, extra fields and wrong data types are rejected.
3. If validation fails, the program builds a repair prompt and tries again.
4. If all attempts fail, it raises `StructuredOutputError`. Invalid data is never returned as a successful result.

## Main functions
- `initial_prompt()` creates the first prompt with the schema and rules.
- `parse_json_response()` parses JSON and requires an object.
- `validate_ticket()` checks the structure, types and allowed values.
- `repair_prompt()` tells the model what failed and asks it to correct the response.
- `generate_structured_ticket()` controls the limited retry loop.

## Connecting a real model
Pass a `model_call` function to `generate_structured_ticket()`. That function should accept a prompt string, call your chosen AI model API, and return the model's response text. The included demo uses predefined responses, so it works without an API key or internet connection.

## Example valid JSON

```json
{
  "category": "technical",
  "priority": "high",
  "summary": "Customer cannot sign in to the application.",
  "needs_human": true
}
```

## Design decision
The validator is strict: it rejects additional fields, unsupported category or priority values, and incorrect data types. A limited retry count prevents an endless repair loop. The program returns only validated data or a clear error.
