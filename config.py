import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

def _need_int(name: str) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        raise RuntimeError(f"ENV {name} is empty. Fill it in .env")
    try:
        return int(raw)
    except ValueError as e:
        raise RuntimeError(f"ENV {name} must be int, got: {raw!r}") from e

@dataclass(frozen=True)
class Config:
    bot_token: str
    access_channel_id: int
    forum_chat_id: int
    forum_thread_id: int

def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("ENV BOT_TOKEN is empty. Fill it in .env")

    return Config(
        bot_token=token,
        access_channel_id=_need_int("ACCESS_CHANNEL_ID"),
        forum_chat_id=_need_int("FORUM_CHAT_ID"),
        forum_thread_id=_need_int("FORUM_THREAD_ID"),
    )
