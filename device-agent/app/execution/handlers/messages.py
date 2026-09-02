from __future__ import annotations

from typing import Any


class WorkerMessageHandler:
    async def handle(self, message: dict[str, Any]) -> dict[str, object] | None:
        if message.get("type") == "command":
            return {
                "type": "command.result",
                "command_id": message.get("command_id"),
                "status": "unsupported",
            }
        return None
