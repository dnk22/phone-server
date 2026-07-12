from __future__ import annotations

import asyncio

from actions.type1_sequential import execute_sequence
from actions.type2_farming import FarmingState
from ws_client import FarmWsClient


async def main() -> None:
    print('[device-agent] sequential demo:', execute_sequence(['login', 'collect', 'publish']))
    farming_state = FarmingState()
    print('[device-agent] first farming action:', farming_state.next_action())
    await FarmWsClient().run()


if __name__ == '__main__':
    asyncio.run(main())
