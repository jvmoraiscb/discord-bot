import asyncio
from collections import deque

from domain.audio.track import AudioTrack

class AudioQueue:
    def __init__(self):
        self._queue: deque[AudioTrack] = deque()
        self._condition = asyncio.Condition()

    async def enqueue(self, track: AudioTrack):
        async with self._condition:
            self._queue.append(track)
            self._condition.notify()

    async def dequeue(self) -> AudioTrack:
        async with self._condition:
            await self._condition.wait_for(
                lambda: not self.empty
            )
            return self._queue.popleft()

    async def clear(self):
        async with self._condition:
            self._queue.clear()

    async def get_tracks(self) -> list[AudioTrack]:
        async with self._condition:
            return list(self._queue)

    @property
    def size(self) -> int:
        return len(self._queue)

    @property
    def empty(self) -> bool:
        return not self._queue
