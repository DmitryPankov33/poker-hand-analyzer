"""HTTP API for the poker hand analyzer.

Run locally:
    python -m uvicorn api:app --reload

Open http://127.0.0.1:8000 for the friendly web page,
or POST to http://127.0.0.1:8000/analyze with a body like:
    {"hole_cards": ["Ah", "Kh"], "board": ["Qh", "Jh", "2c"]}

Interactive API docs at http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from analyzer import analyze

app = FastAPI(title="Poker Hand Analyzer", version="1.0.0")


class AnalyzeRequest(BaseModel):
    hole_cards: list[str] = Field(..., min_length=2, max_length=2, examples=[["Ah", "Kh"]])
    board: list[str] = Field(default_factory=list, examples=[["Qh", "Jh", "2c"]])
    pot_size: float | None = Field(default=None, ge=0, examples=[100])
    bet_to_call: float | None = Field(default=None, ge=0, examples=[25])
    num_opponents: int = Field(default=1, ge=1, examples=[1])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze_hand(request: AnalyzeRequest):
    try:
        return analyze(
            request.hole_cards, request.board, request.pot_size, request.bet_to_call, request.num_opponents
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


app.mount("/", StaticFiles(directory="static", html=True), name="static")
