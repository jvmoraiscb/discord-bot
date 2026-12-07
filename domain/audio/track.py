from dataclasses import dataclass

@dataclass
class AudioMetadata:
    duration_in_seconds: int

@dataclass
class AudioTrack:
    source: str
    metadata: AudioMetadata
    requested_by_user_id: int
