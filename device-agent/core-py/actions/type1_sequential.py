from __future__ import annotations

from typing import Iterable


def execute_sequence(steps: Iterable[str]) -> list[str]:
    return [f'step:{step}' for step in steps]
