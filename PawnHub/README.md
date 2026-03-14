# PawnHub

PawnHub is a modern chess platform built with Python and Streamlit, inspired by lichess.org and chess.com.

## Features

- Chess engine with move validation, PGN, FEN, checkmate and draw handling
- Play modes: Player vs Player, Player vs Bot, and Bot vs Bot simulation hooks
- Bot opponents with ELO-like difficulty levels (400/1000/1600/2200)
- Multiplayer services with queue matchmaking, private lobby codes, and spectator stubs
- Training coach (Dr. Wolf style) with mistake detection and move suggestions
- Puzzle training with rating, streak, and accuracy tracking
- User auth with JWT (signup/login/logout)
- User profile dashboard and analytics with Plotly
- Game analysis board with optional Stockfish integration
- Optional FastAPI API layer for external clients
- Realtime multiplayer API with WebSockets and Streamlit polling bridge
- Custom drag-and-drop board component with animated piece movement

## Project Structure

```text
PawnHub/
  backend/
    chess_engine/
    training_engine/
    matchmaking/
    rating_system/
    models/
    services/
    database/
  app/
    pages/
    components/
    dashboards/
    visualizations/
  streamlit_app.py
  requirements.txt
  README.md
```

## Local Run

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

1. Configure environment variables (`.env` example):

```env
DATABASE_URL=sqlite:///pawnhub.db
SECRET_KEY=change-this-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
STOCKFISH_PATH=
REDIS_URL=
```

1. Start app:

```bash
streamlit run streamlit_app.py
```

## PostgreSQL Setup

Set:

```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/pawnhub
```

## Optional API Layer

```bash
uvicorn backend.services.api:app --reload

### Realtime Endpoints

- `POST /multiplayer/create`
- `POST /multiplayer/{game_id}/join`
- `POST /multiplayer/{game_id}/move`
- `GET /multiplayer/{game_id}/state`
- `GET /multiplayer/{game_id}/poll?since=<version>`
- `WS /ws/multiplayer/{game_id}/{user_id}`

Use the `Play Game -> Multiplayer -> Realtime Multiplayer Bridge` panel in Streamlit to create/join games and poll updates.
```

## Deployment

### Streamlit Cloud

- Push repository to GitHub.
- Set `requirements.txt`.
- Add secrets in Streamlit Cloud dashboard.
- Use `streamlit_app.py` as entrypoint.

### Docker

```bash
docker build -t pawnhub .
docker run -p 8501:8501 --env-file .env pawnhub
```

### Render

- Create a new Web Service from the repo.
- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run streamlit_app.py --server.port $PORT --server.address 0.0.0.0`

## Tests

```bash
pytest -q
```
