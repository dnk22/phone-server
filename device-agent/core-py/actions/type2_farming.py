from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FarmingState:
    phase: str = 'idle'
    stamina: int = 100

    def next_action(self) -> str:
        if self.stamina <= 20:
            self.phase = 'rest'
            return 'rest'
        self.phase = 'farm'
        self.stamina -= 5
        return 'farm'
