from __future__ import annotations

import json
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, TextIO


@dataclass
class TraceEmitter:
    """JSONL trace sink. Langfuse adapter lands in weeks 1–2 once Langfuse is up."""

    sink: TextIO = field(default_factory=lambda: sys.stderr)

    def _emit(self, payload: dict[str, Any]) -> None:
        payload["ts"] = datetime.now(timezone.utc).isoformat()
        self.sink.write(json.dumps(payload, default=str) + "\n")
        self.sink.flush()

    def start(self, agent_id: str, user_input: str) -> str:
        trace_id = f"tr_{uuid.uuid4().hex[:12]}"
        self._emit(
            {
                "event": "trace.start",
                "trace_id": trace_id,
                "agent_id": agent_id,
                "user_input_preview": user_input[:200],
            }
        )
        return trace_id

    def turn(
        self,
        trace_id: str,
        iteration: int,
        stop_reason: str | None,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int,
        cost_gbp: float,
    ) -> None:
        self._emit(
            {
                "event": "trace.turn",
                "trace_id": trace_id,
                "iteration": iteration,
                "stop_reason": stop_reason,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cached_input_tokens": cached_input_tokens,
                "cost_gbp": round(cost_gbp, 6),
            }
        )

    def tool_call(
        self,
        trace_id: str,
        tool_name: str,
        tool_input: dict[str, Any],
        tool_use_id: str,
    ) -> None:
        self._emit(
            {
                "event": "trace.tool_call",
                "trace_id": trace_id,
                "tool_name": tool_name,
                "tool_use_id": tool_use_id,
                "input": tool_input,
            }
        )

    def tool_result(
        self,
        trace_id: str,
        tool_use_id: str,
        result: str,
        is_error: bool = False,
    ) -> None:
        self._emit(
            {
                "event": "trace.tool_result",
                "trace_id": trace_id,
                "tool_use_id": tool_use_id,
                "result_preview": result[:500],
                "is_error": is_error,
            }
        )

    def approval_required(
        self,
        trace_id: str,
        tool_name: str,
        tool_input: dict[str, Any],
    ) -> None:
        self._emit(
            {
                "event": "trace.approval_required",
                "trace_id": trace_id,
                "tool_name": tool_name,
                "input": tool_input,
            }
        )

    def end(
        self,
        trace_id: str,
        total_cost_gbp: float,
        iterations: int,
        status: str,
    ) -> None:
        self._emit(
            {
                "event": "trace.end",
                "trace_id": trace_id,
                "status": status,
                "iterations": iterations,
                "total_cost_gbp": round(total_cost_gbp, 6),
            }
        )
