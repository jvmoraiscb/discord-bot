import logging
from collections.abc import Awaitable, Callable

from domain.audio.queue import AudioQueue
from domain.audio.track import AudioTrack
from services.audio_player import AudioPlayer

logger = logging.getLogger(__name__)

class AudioService:
    def __init__(self) -> None:
        self._queues: dict[int, AudioQueue] = {}
        self._players: dict[int, AudioPlayer] = {}

        logger.debug("AudioService initialized")

    def get_guild_queue(self, guild_id: int) -> AudioQueue:
        if guild_id not in self._queues:
            self._queues[guild_id] = AudioQueue()
            logger.info("Created audio queue for guild '%s'", guild_id)

        return self._queues[guild_id]

    def get_guild_player(self, guild_id: int) -> AudioPlayer | None:
        player = self._players.get(guild_id)

        if player is None:
            logger.debug("No AudioPlayer found for guild '%s'", guild_id)

        return player

    async def remove_guild_queue(self, guild_id: int) -> None:
        queue = self._queues.get(guild_id)

        if queue is None:
            logger.warning(
                "Cannot remove audio queue: no queue found for guild '%s'",
                guild_id
            )
            return

        logger.info("Removing audio queue for guild '%s'", guild_id)

        await self.stop_guild_player(guild_id)

        self._queues.pop(guild_id)

        logger.info("Removed audio queue for guild '%s'", guild_id)

    async def enqueue_guild(
        self,
        guild_id: int,
        track: AudioTrack
    ) -> None:
        queue = self.get_guild_queue(guild_id)

        await queue.enqueue(track)

        logger.info(
            "Enqueued track '%s' for guild '%s' "
            "(requested by user '%s', queue size: %s)",
            track.source,
            guild_id,
            track.requested_by_user_id,
            queue.size
        )

    async def start_guild_player(
        self,
        guild_id: int,
        play_track: Callable[[AudioTrack], Awaitable[None]],
        resume_track: Callable[[], None],
        pause_track: Callable[[], None],
        skip_track: Callable[[], None]
    ) -> None:
        if guild_id in self._players:
            logger.warning(
                "Cannot start AudioPlayer: one is already registered "
                "for guild '%s'",
                guild_id
            )
            return

        logger.info("Starting AudioPlayer for guild '%s'", guild_id)

        queue = self.get_guild_queue(guild_id)

        player = AudioPlayer(
            queue,
            play_track,
            resume_track,
            pause_track,
            skip_track
        )

        self._players[guild_id] = player

        try:
            await player.start()
        except Exception:
            self._players.pop(guild_id, None)
            logger.exception(
                "Failed to start AudioPlayer for guild '%s'",
                guild_id
            )
            raise

        logger.info("AudioPlayer started for guild '%s'", guild_id)

    async def clear_guild_queue(self, guild_id: int) -> None:
        queue = self._queues.get(guild_id)

        if queue is None:
            logger.warning(
                "Cannot clear audio queue: no queue found for guild '%s'",
                guild_id
            )
            return

        previous_size = queue.size

        await queue.clear()

        logger.info(
            "Cleared audio queue for guild '%s' (removed %s track(s))",
            guild_id,
            previous_size
        )

    async def stop_guild_player(self, guild_id: int) -> None:
        player = self._players.pop(guild_id, None)

        if player is None:
            logger.debug("No AudioPlayer to stop for guild '%s'", guild_id)
            return

        logger.info("Stopping AudioPlayer for guild '%s'", guild_id)

        try:
            await player.stop()
        except Exception:
            logger.exception(
                "Failed to stop AudioPlayer for guild '%s'",
                guild_id
            )
            raise

        logger.info("Stopped AudioPlayer for guild '%s'", guild_id)

    async def stop_players(self) -> None:
        logger.info("Stopping all AudioPlayers")

        for guild_id in list(self._players.keys()):
            try:
                await self.stop_guild_player(guild_id)
            except Exception:
                logger.exception(
                    "Failed to stop AudioPlayer for guild '%s'",
                    guild_id
                )

        logger.info("Finished stopping AudioPlayers")
