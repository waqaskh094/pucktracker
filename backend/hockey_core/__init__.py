"""Hockey tracking core: puck tracker, player tracker + teams, possession, JSON output."""
from .config import Config
from .pipeline import process_video

__all__ = ["Config", "process_video"]
