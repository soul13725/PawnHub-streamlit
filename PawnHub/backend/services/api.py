from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.session import SessionLocal, init_db
from backend.models import Puzzle
from backend.services.auth_service import login, signup
from backend.services.puzzle_service import check_solution, get_random_puzzle
from backend.services.realtime_multiplayer import realtime_service


app = FastAPI(title="PawnHub API")
init_db()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class AuthRequest(BaseModel):
    username: str
    password: str


class PuzzleTryRequest(BaseModel):
    puzzle_id: int
    attempted_uci: str


class RealtimeCreateRequest(BaseModel):
    user_id: int
    mode: str = "rapid"


class RealtimeJoinRequest(BaseModel):
    user_id: int


class RealtimeMoveRequest(BaseModel):
    user_id: int
    uci_move: str


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/auth/signup")
def api_signup(payload: AuthRequest, db: Session = Depends(get_db)):
    try:
        user = signup(db, payload.username, payload.password)
        db.commit()
        return {"id": user.id, "username": user.username}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/auth/login")
def api_login(payload: AuthRequest, db: Session = Depends(get_db)):
    try:
        user, token = login(db, payload.username, payload.password)
        return {"id": user.id, "username": user.username, "token": token}
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.get("/puzzles/random")
def api_random_puzzle(db: Session = Depends(get_db)):
    puzzle = get_random_puzzle(db)
    return {
        "id": puzzle.id,
        "fen": puzzle.fen,
        "puzzle_type": puzzle.puzzle_type,
        "rating": puzzle.rating,
    }


@app.post("/puzzles/check")
def api_check_puzzle(payload: PuzzleTryRequest, db: Session = Depends(get_db)):
    puzzle = db.get(Puzzle, payload.puzzle_id)
    if puzzle is None:
        raise HTTPException(status_code=404, detail="Puzzle not found")
    return {"correct": check_solution(puzzle, payload.attempted_uci)}


@app.post("/multiplayer/create")
async def api_multiplayer_create(payload: RealtimeCreateRequest):
    game = realtime_service.create_game(white_id=payload.user_id, mode=payload.mode)
    state = realtime_service.game_state(game.game_id)
    await realtime_service.ws_hub.broadcast(game.game_id, {"type": "state", "state": state})
    return state


@app.post("/multiplayer/{game_id}/join")
async def api_multiplayer_join(game_id: str, payload: RealtimeJoinRequest):
    try:
        game = realtime_service.join_game(game_id, user_id=payload.user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    state = realtime_service.game_state(game.game_id)
    await realtime_service.ws_hub.broadcast(game.game_id, {"type": "state", "state": state})
    return state


@app.post("/multiplayer/{game_id}/move")
async def api_multiplayer_move(game_id: str, payload: RealtimeMoveRequest):
    try:
        game = realtime_service.apply_move(game_id, user_id=payload.user_id, uci_move=payload.uci_move)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    state = realtime_service.game_state(game.game_id)
    await realtime_service.ws_hub.broadcast(game.game_id, {"type": "state", "state": state})
    return state


@app.get("/multiplayer/{game_id}/state")
def api_multiplayer_state(game_id: str):
    try:
        return realtime_service.game_state(game_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/multiplayer/{game_id}/poll")
def api_multiplayer_poll(game_id: str, since: int = 0):
    try:
        return realtime_service.poll_events(game_id, since_version=since)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.websocket("/ws/multiplayer/{game_id}/{user_id}")
async def ws_multiplayer(websocket: WebSocket, game_id: str, user_id: int):
    await realtime_service.ws_hub.connect(game_id, websocket)
    try:
        try:
            await websocket.send_json({"type": "hello", "user_id": user_id, "state": realtime_service.game_state(game_id)})
        except ValueError:
            await websocket.send_json({"type": "error", "message": "Game not found"})
        while True:
            # Keeps the socket alive and supports optional ping from client.
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        realtime_service.ws_hub.disconnect(game_id, websocket)

