from __future__ import annotations

import asyncio
from concurrent.futures import Executor

from app.domain.video_download.models import InspectedVideo
from app.integrations.yt_dlp import YtDlpClient


class InspectVideo:
    def __init__(self, client: YtDlpClient, executor: Executor) -> None:
        self._client = client
        self._executor = executor

    async def execute(self, url: str) -> InspectedVideo:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, self._client.inspect, url)
