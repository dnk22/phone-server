from __future__ import annotations

from typing import Protocol


class UIAutomationPort(Protocol):
    async def available(self) -> bool: ...


# Concrete U2 integration is intentionally deferred. This Worker-only port keeps
# future UI automation outside the Master and stream runtimes.
