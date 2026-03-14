from __future__ import annotations

import asyncio
import threading
import uuid
from dataclasses import dataclass, field

import chess
from fastapi import WebSocket


@dataclass
class RealtimeGame:
    game_id: str
    mode: str
    white_id: int
    black_id: int | None = None
    board: chess.Board = field(default_factory=chess.Board)
    moves: list[str] = field(default_factory=list)
    status: str = "waiting"
    version: int = 0
    result: str | None = None


class WebSocketHub:
    def __init__(self):
        self._connections: dict[str, set[WebSocket]] = {}
        self._lock = threading.Lock()

    async def connect(self, game_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        with self._lock:
            self._connections.setdefault(game_id, set()).add(websocket)

    def disconnect(self, game_id: str, websocket: WebSocket) -> None:
        with self._lock:
            sockets = self._connections.get(game_id)
            if not sockets:
                return
            sockets.discard(websocket)
            if not sockets:
                self._connections.pop(game_id, None)

    async def broadcast(self, game_id: str, payload: dict) -> None:
        with self._lock:
            sockets = list(self._connections.get(game_id, set()))
        if not sockets:
            return

        coros = [socket.send_json(payload) for socket in sockets]
        results = await asyncio.gather(*coros, return_exceptions=True)
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                self.disconnect(game_id, sockets[idx])


class RealtimeMultiplayerService:
    def __init__(self):
        self._games: dict[str, RealtimeGame] = {}
        self._events: dict[str, list[dict]] = {}
        self._lock = threading.Lock()
        self.ws_hub = WebSocketHub()

    def create_game(self, white_id: int, mode: str) -> RealtimeGame:
        game_id = uuid.uuid4().hex[:10]
        game = RealtimeGame(game_id=game_id, mode=mode, white_id=white_id)
        with self._lock:
            self._games[game_id] = game
            self._events[game_id] = []
        self._append_event(game, "created", {"white_id": white_id, "mode": mode})
        return game

    def join_game(self, game_id: str, user_id: int) -> RealtimeGame:
        with self._lock:
            game = self._games.get(game_id)
            if game is None:
                raise ValueError("Game not found")
            if game.black_id is not None and user_id not in (game.white_id, game.black_id):
                raise ValueError("Game already has two players")
            if user_id == game.white_id:
                return game
            game.black_id = user_id
            game.status = "active"
        self._append_event(game, "joined", {"black_id": user_id})
        return game

    def get_game(self, game_id: str) -> RealtimeGame:
        with self._lock:
            game = self._games.get(game_id)
        if game is None:
            raise ValueError("Game not found")
        return game

    def apply_move(self, game_id: str, user_id: int, uci_move: str) -> RealtimeGame:
        with self._lock:
            game = self._games.get(game_id)
            if game is None:
                raise ValueError("Game not found")

            if game.status == "finished":
                raise ValueError("Game already finished")
            if game.black_id is None:
                raise ValueError("Waiting for opponent")

            expected = game.white_id if game.board.turn == chess.WHITE else game.black_id
            if user_id != expected:
                raise ValueError("Not your turn")

            move = chess.Move.from_uci(uci_move)
            if move not in game.board.legal_moves:
                raise ValueError("Illegal move")

            san = game.board.san(move)
            game.board.push(move)
            game.moves.append(uci_move)
            game.status = "active"

            if game.board.is_game_over(claim_draw=True):
                game.status = "finished"
                game.result = game.board.result(claim_draw=True)

        self._append_event(game, "move", {"uci": uci_move, "san": san})
        if game.status == "finished":
            self._append_event(game, "finished", {"result": game.result})
        return game

    def poll_events(self, game_id: str, since_version: int) -> dict:
        game = self.get_game(game_id)
        with self._lock:
            events = [event for event in self._events.get(game_id, []) if event["version"] > since_version]
        return {
            "events": events,
            "version": game.version,
            "state": self.game_state(game_id),
        }

    def game_state(self, game_id: str) -> dict:
        game = self.get_game(game_id)
        return {
            "game_id": game.game_id,
            "mode": game.mode,
            "white_id": game.white_id,
            "black_id": game.black_id,
            "fen": game.board.fen(),
            "moves": game.moves,
            "turn": "white" if game.board.turn == chess.WHITE else "black",
            "status": game.status,
            "result": game.result,
            "version": game.version,
        }

    def _append_event(self, game: RealtimeGame, kind: str, payload: dict) -> None:
        with self._lock:
            game.version += 1
            event = {"version": game.version, "type": kind, **payload}
            self._events.setdefault(game.game_id, []).append(event)


realtime_service = RealtimeMultiplayerService()
