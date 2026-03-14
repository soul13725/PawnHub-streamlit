from __future__ import annotations

import random
import string
from collections import deque

import redis

from backend.config import settings


class MatchmakingService:
    def __init__(self):
        self._queue = deque()
        self._private_lobbies: dict[str, int] = {}
        self._active_games: dict[str, dict] = {}
        self._redis = None

        if settings.redis_url:
            try:
                self._redis = redis.from_url(settings.redis_url, decode_responses=True)
                self._redis.ping()
            except Exception:
                self._redis = None

    def enqueue(self, user_id: int, mode: str) -> None:
        if self._redis:
            self._redis.rpush(f"queue:{mode}", user_id)
            return
        if (user_id, mode) not in self._queue:
            self._queue.append((user_id, mode))

    def find_match(self, user_id: int, mode: str) -> tuple[int, int] | None:
        if self._redis:
            queue_key = f"queue:{mode}"
            waiting = self._redis.lrange(queue_key, 0, -1)
            for candidate in waiting:
                if int(candidate) != user_id:
                    self._redis.lrem(queue_key, 1, str(candidate))
                    self._redis.lrem(queue_key, 1, str(user_id))
                    return user_id, int(candidate)
            return None

        for candidate_id, candidate_mode in list(self._queue):
            if candidate_mode == mode and candidate_id != user_id:
                self._queue.remove((candidate_id, candidate_mode))
                if (user_id, mode) in self._queue:
                    self._queue.remove((user_id, mode))
                return user_id, candidate_id
        return None

    def create_private_game_code(self, owner_user_id: int) -> str:
        code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        self._private_lobbies[code] = owner_user_id
        return code

    def join_private_game(self, code: str, user_id: int) -> tuple[int, int] | None:
        owner = self._private_lobbies.get(code)
        if owner is None or owner == user_id:
            return None
        del self._private_lobbies[code]
        return owner, user_id

    def set_active_game(self, game_key: str, payload: dict) -> None:
        self._active_games[game_key] = payload

    def get_active_game(self, game_key: str) -> dict | None:
        return self._active_games.get(game_key)
