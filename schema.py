"""
Defines the step protocol used between the LLM and the agent loop.

The model outputs one of three step kinds per turn:
  REASON   — internal planning
  EXECUTE  — tool invocation
  RESPOND  — final reply to the user

The loop itself injects FEEDBACK messages after tool execution.
"""

import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any


class StepKind(str, Enum):
    REASON = "REASON"
    EXECUTE = "EXECUTE"
    RESPOND = "RESPOND"


@dataclass
class ParsedStep:
    kind: StepKind
    content: Any  # str for REASON/RESPOND; dict for EXECUTE


_JSON_PATTERN = re.compile(r"\{.*\}", re.DOTALL)


def _pull_json(text: str) -> dict:
    """Extract the first JSON object from an arbitrary string."""
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    match = _JSON_PATTERN.search(text)
    if not match:
        raise json.JSONDecodeError("No JSON object found in response.", text, 0)

    obj = json.loads(match.group(0))
    if not isinstance(obj, dict):
        raise json.JSONDecodeError("Top-level value is not an object.", text, 0)
    return obj


def decode_step(raw_text: str) -> ParsedStep:
    """Parse a raw model response into a typed ParsedStep.

    Raises:
        json.JSONDecodeError: if the text contains no valid JSON object.
        ValueError: if the step kind is unrecognised or required fields are missing.
    """
    obj = _pull_json(raw_text)

    kind_raw = obj.get("step")
    try:
        kind = StepKind(kind_raw)
    except (ValueError, TypeError):
        valid = [k.value for k in StepKind]
        raise ValueError(f"Unknown step '{kind_raw}'. Expected one of {valid}.")

    if kind == StepKind.EXECUTE:
        tool_name = obj.get("tool_name")
        tool_params = obj.get("tool_args")
        if not isinstance(tool_params, dict):
            raise ValueError("EXECUTE steps must include 'tool_args' as an object.")
        content = {"tool": tool_name, "params": tool_params}
    else:
        text_body = obj.get("content")
        if not isinstance(text_body, str):
            raise ValueError(f"{kind.value} steps must include a string 'content' field.")
        content = text_body

    return ParsedStep(kind=kind, content=content)


def feedback_message(observation: str) -> dict:
    """Build a user-role FEEDBACK message to inject after tool execution."""
    return {
        "role": "user",
        "content": json.dumps({"step": "FEEDBACK", "content": observation}),
    }


def feedback_image_message(b64_png: str, caption: str) -> dict:
    """Build a multimodal FEEDBACK message carrying a PNG screenshot."""
    return {
        "role": "user",
        "content": [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": b64_png,
                },
            },
            {
                "type": "text",
                "text": json.dumps({"step": "FEEDBACK", "content": caption}),
            },
        ],
    }
