"""
AgentRunner — the main reasoning loop.

Orchestrates multi-turn conversations with the LLM, dispatches tool calls
through ToolExecutor, and injects FEEDBACK messages back into the dialogue.
"""

import json
import os
from typing import Any

import anthropic
from dotenv import load_dotenv

from executor import ToolExecutor
from prompt import build_system_prompt
from schema import (
    ParsedStep,
    StepKind,
    decode_step,
    feedback_image_message,
    feedback_message,
)


load_dotenv()

_IMAGE_PREFIX = "IMAGE_BASE64:"

_RETRY_PROMPT = (
    "FORMAT ERROR: your last response was not a valid JSON object. "
    "Respond with exactly one JSON object and nothing else."
)

_VIOLATION_TEMPLATE = (
    '{{"step":"FEEDBACK","content":"Protocol violation: {error}. '
    'Fix yourself and continue with the next valid step."}}'
)


class AgentRunner:
    """Drives the agent loop: call LLM → parse step → execute → inject feedback."""

    def __init__(self) -> None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set in the environment.")

        model_name = os.environ.get("MODEL_NAME", "claude-sonnet-4-6")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model_name

        self._executor = ToolExecutor()
        self._system_prompt = build_system_prompt(
            {"tools": self._executor.available_tools}
        )
        self.dialogue: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Main REPL loop — reads user input and processes each turn."""
        print("Web Cloning AI Agent  |  type 'exit' to quit\n")
        try:
            while True:
                user_input = input("\033[92mYou > \033[0m").strip()
                if not user_input:
                    continue
                if user_input.lower() in {"exit", "quit", "bye"}:
                    print("Session ended.")
                    break
                self._process_turn(user_input)
        except KeyboardInterrupt:
            print("\nSession interrupted.")

    # ------------------------------------------------------------------
    # Turn handling
    # ------------------------------------------------------------------

    def _process_turn(self, user_message: str) -> None:
        """Append a user message and run the reasoning loop until RESPOND."""
        self.dialogue.append({"role": "user", "content": user_message})

        while True:
            try:
                response_text = self._stream_response()
                self.dialogue.append({"role": "assistant", "content": response_text})
                step = decode_step(response_text)

                if step.kind == StepKind.REASON:
                    self._on_reason(step)
                elif step.kind == StepKind.EXECUTE:
                    self._on_execute(step)
                    continue
                else:
                    self._on_respond(step)
                    return

            except json.JSONDecodeError:
                print("\n[parse error] model returned non-JSON — retrying…")
                self.dialogue.append({"role": "user", "content": _RETRY_PROMPT})

            except ValueError as err:
                print(f"\n[protocol error] {err}")
                self.dialogue.append(
                    {
                        "role": "user",
                        "content": _VIOLATION_TEMPLATE.format(error=str(err)),
                    }
                )

            except Exception as err:
                print(f"\n[fatal] {err}")
                return

    def _on_reason(self, step: ParsedStep) -> None:
        print(f"\n🧠 \033[94mREASON:\033[0m {step.content}")
        self.dialogue.append(
            feedback_message("Reasoning noted. Proceed to the next step.")
        )

    def _on_execute(self, step: ParsedStep) -> None:
        tool_name: str = step.content["tool"]
        params: dict = step.content["params"]

        if tool_name not in self._executor.available_tools:
            self.dialogue.append(
                feedback_message(f"Error: tool '{tool_name}' does not exist.")
            )
            return

        print(f"\n🔧 \033[93mEXECUTE:\033[0m {tool_name}")
        print(f"   params: {params}")

        result = self._executor.dispatch(tool_name, params)
        print(f"📥 \033[95mRESULT:\033[0m {str(result)[:200]}…")

        if isinstance(result, str) and result.startswith(_IMAGE_PREFIX):
            b64_data = result[len(_IMAGE_PREFIX):]
            caption = (
                "Screenshot delivered above. Study every visual detail — colors, "
                "layout, typography, spacing, sections — and match them exactly in your clone."
            )
            self.dialogue.append(feedback_image_message(b64_data, caption))
        else:
            self.dialogue.append(feedback_message(result))

    def _on_respond(self, step: ParsedStep) -> None:
        print(f"\n🤖 \033[92mAGENT:\033[0m {step.content}\n")

    # ------------------------------------------------------------------
    # LLM call (streaming)
    # ------------------------------------------------------------------

    def _stream_response(self) -> str:
        """Call the LLM with streaming; return the full response text.

        Streaming ensures the first token arrives within a second or two,
        preventing the terminal from appearing frozen during long model calls.
        """
        messages = [m for m in self.dialogue if m.get("role") != "system"]

        collected: list[str] = []
        dot_count = 0
        print("   \033[90m⏳ thinking", end="", flush=True)

        with self._client.messages.stream(
            model=self._model,
            max_tokens=8_096,
            system=self._system_prompt,
            messages=messages,  # type: ignore[arg-type]
        ) as stream:
            for chunk in stream.text_stream:
                collected.append(chunk)
                dot_count += len(chunk)
                if dot_count >= 20:
                    print(".", end="", flush=True)
                    dot_count = 0

        print("\033[0m", end="\r", flush=True)
        print("                              ", end="\r", flush=True)
        return "".join(collected)
