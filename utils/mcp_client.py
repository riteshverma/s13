"""
Minimal MCP-style client that sends tool output to Gemini.
This wraps a Gemini request in an MCP tool-call shaped payload.
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict, Optional

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


DEFAULT_OUTPUT = (
    'File "C:\\Users\\Monisha Srivastava\\Downloads\\S14 Share\\S14B\\utils\\fdom\\element_interactor.py", '
    "line 860, in main\n"
    "    interactor = ElementInteractor(args.app_name)\n"
    "                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n"
    'File "C:\\Users\\Monisha Srivastava\\Downloads\\S14 Share\\S14B\\utils\\fdom\\element_interactor.py", '
    "line 98, in __init__\n"
    "    raise Exception(f\"Failed to launch app: {launch_result.get('error', 'Unknown error')}\")\n"
    "Exception: Failed to launch app: [WinError 2] The system cannot find the file specified\n"
)


class McpClient:
    """Minimal MCP client wrapper for Gemini analysis."""

    def __init__(self, model: str = "gemini-1.5-pro", api_key_env: str = "GEMINI_API_KEY") -> None:
        self.model = model
        self.api_key = os.getenv(api_key_env)
        self.client = None
        if GEMINI_AVAILABLE and self.api_key:
            self.client = genai.Client(api_key=self.api_key)

    def build_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Build a minimal MCP-style tool call payload."""
        return {
            "jsonrpc": "2.0",
            "id": "local-1",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }

    def send_output_to_gemini(self, output_text: str, tool_name: str = "analyze_error") -> Dict[str, Any]:
        """Send tool output to Gemini and return a structured response."""
        request_payload = self.build_tool_call(tool_name, {"output": output_text})
        prompt = (
            "You are an MCP tool router. Analyze the tool output and return a concise "
            "remediation plan with likely root cause.\n\n"
            f"Tool call:\n{json.dumps(request_payload, indent=2)}\n\n"
            f"Tool output:\n{output_text}\n"
        )

        if not self.client:
            return {
                "ok": False,
                "error": "Gemini client not available. Install google-genai and set GEMINI_API_KEY.",
                "request": request_payload,
            }

        model_used = self.model
        response = self._try_generate(prompt, model_used)
        if response is None:
            fallback_model = self._pick_fallback_model()
            if not fallback_model:
                return {
                    "ok": False,
                    "error": "No compatible Gemini model found for generateContent.",
                    "request": request_payload,
                }
            model_used = fallback_model
            response = self._try_generate(prompt, model_used)
            if response is None:
                return {
                    "ok": False,
                    "error": f"Failed to generate content with model '{model_used}'.",
                    "request": request_payload,
                }

        return {
            "ok": True,
            "request": request_payload,
            "model_used": model_used,
            "response_text": response.text,
        }

    def _try_generate(self, prompt: str, model: str):
        try:
            return self.client.models.generate_content(
                model=model,
                contents=prompt,
            )
        except Exception:
            return None

    def _pick_fallback_model(self) -> Optional[str]:
        try:
            models = self.client.models.list()
        except Exception:
            return None

        for model in models:
            supported = getattr(model, "supported_actions", None) or getattr(model, "supported_methods", None)
            if supported and "generateContent" in supported:
                return model.name

        for model in models:
            if "gemini" in model.name:
                return model.name
        return None


def _tail_lines(text: str, max_lines: Optional[int]) -> str:
    if not max_lines or max_lines <= 0:
        return text
    lines = text.splitlines()
    return "\n".join(lines[-max_lines:])


def _load_output_text(
    output_text: Optional[str],
    output_file: Optional[str],
    tail_lines: Optional[int],
) -> str:
    if output_file:
        with open(output_file, "r", encoding="utf-8") as handle:
            content = handle.read().strip()
        return _tail_lines(content, tail_lines)
    if output_text:
        return _tail_lines(output_text, tail_lines)
    return DEFAULT_OUTPUT


def main() -> None:
    parser = argparse.ArgumentParser(description="Send tool output to Gemini using MCP-style payloads.")
    parser.add_argument("--output", help="Raw output text to send")
    parser.add_argument("--output-file", help="Path to a file containing output text")
    parser.add_argument("--tail-lines", type=int, default=200, help="Only send the last N lines")
    parser.add_argument("--tool", default="analyze_error", help="Tool name for the MCP payload")
    parser.add_argument("--model", default="gemini-1.5-pro", help="Gemini model name")
    args = parser.parse_args()

    output_text = _load_output_text(args.output, args.output_file, args.tail_lines)
    client = McpClient(model=args.model)
    result = client.send_output_to_gemini(output_text, tool_name=args.tool)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
