from __future__ import annotations

import chess
import chess.pgn


class ChessEngine:
    def __init__(self, fen: str | None = None):
        self.board = chess.Board(fen=fen) if fen else chess.Board()

    def legal_moves_uci(self) -> list[str]:
        return [move.uci() for move in self.board.legal_moves]

    def is_legal(self, uci_move: str) -> bool:
        try:
            move = chess.Move.from_uci(uci_move)
        except ValueError:
            return False
        return move in self.board.legal_moves

    def push_move(self, uci_move: str) -> str:
        move = chess.Move.from_uci(uci_move)
        if move not in self.board.legal_moves:
            raise ValueError(f"Illegal move: {uci_move}")
        san = self.board.san(move)
        self.board.push(move)
        return san

    def game_status(self) -> dict:
        return {
            "is_check": self.board.is_check(),
            "is_checkmate": self.board.is_checkmate(),
            "is_stalemate": self.board.is_stalemate(),
            "is_insufficient_material": self.board.is_insufficient_material(),
            "can_claim_draw": self.board.can_claim_draw(),
            "result": self.board.result(claim_draw=True) if self.board.is_game_over(claim_draw=True) else "*",
        }

    def export_pgn(self, headers: dict | None = None) -> str:
        game = chess.pgn.Game()
        if headers:
            for key, value in headers.items():
                game.headers[key] = value

        node = game
        tmp = chess.Board()
        for move in self.board.move_stack:
            node = node.add_variation(move)
            tmp.push(move)

        if tmp.is_game_over(claim_draw=True):
            game.headers["Result"] = tmp.result(claim_draw=True)
        return str(game)
