# Poker Hand Analyzer

Given a Texas Hold'em hand (hole cards + community board), this tool reports:

- The current best 5-card hand
- Outs — cards that would meaningfully improve the hand (two pair or better)
- Odds of improving on the next card / by the river (rule of 4 and 2)
- A plain-English strength label (preflop starting-hand quality, or made-hand/draw strength postflop)
- A Fold / Call / Raise / Check recommendation, with the reasoning spelled out

Input and output are JSON. The same `analyze()` function is exposed three ways: a CLI script, a test suite, and an HTTP API + web UI.

Live demo: **https://poker-hand-analyzer.onrender.com** (free tier — first load after inactivity can take 30-60s to wake up)

## Project layout

| File | Purpose |
|---|---|
| `cards.py` | Card parsing, deck generation, validation (format + duplicates) |
| `evaluator.py` | Scores any 5+ card combination into a poker hand rank |
| `analyzer.py` | Combines evaluation + outs + odds + pot-odds recommendation into the JSON result |
| `main.py` | CLI entry point |
| `api.py` | FastAPI HTTP wrapper, also serves the web UI |
| `static/index.html` | Browser-based UI — pick cards from dropdowns, see results |
| `test_analyzer.py` | Pytest suite |
| `Dockerfile` | Container build for the API |

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### Web UI

```bash
python -m uvicorn api:app --reload
```

Open `http://127.0.0.1:8000` in a browser — pick your cards and (optionally) pot size, bet to call, and number of opponents from dropdowns, then click "Analyze my hand."

### CLI

```bash
python main.py example_input.json
```

or pass JSON inline (bash):

```bash
python main.py '{"hole_cards": ["Ah", "Kh"], "board": ["Qh", "Jh", "2c"]}'
```

### HTTP API

POST to `http://127.0.0.1:8000/analyze`:

```json
{
  "hole_cards": ["Ah", "Kh"],
  "board": ["Qh", "Jh", "2c"],
  "pot_size": 100,
  "bet_to_call": 20,
  "num_opponents": 1
}
```

`pot_size`, `bet_to_call`, and `num_opponents` are all optional — without them, the recommendation falls back to hand-strength alone instead of pot odds.

Interactive docs (Swagger UI) at `http://127.0.0.1:8000/docs`.

### Docker

```bash
docker build -t poker-analyzer .
docker run -p 8000:8000 poker-analyzer
```

### Tests

```bash
python -m pytest -v
```

## Example

Input — `Ah Kh` on a `Qh Jh 2c` flop (nut flush draw + open-ended straight draw), facing a 20 bet into a 100 pot:

```json
{
  "current_hand": "High Card",
  "outs": 12,
  "out_cards": ["2h", "3h", "4h", "5h", "6h", "7h", "8h", "9h", "Ts", "Th", "Td", "Tc"],
  "improve_chance": {"next_card": "24.0%", "by_river": "48.0%"},
  "hand_strength": "Strong draw",
  "recommendation": {
    "action": "Call",
    "reasoning": "Your equity (48.0%) beats the 16.7% needed to call profitably with 12 outs.",
    "pot_odds_required": "16.7%",
    "your_equity": "48.0%"
  }
}
```

## Design notes

- **Outs definition**: only cards that improve the hand to two pair or better count as outs. A card that merely turns "high card" into "one pair" isn't counted — that matches how outs are conventionally discussed in poker strategy, even though it's a simplification.
- **Odds**: uses the standard "rule of 4 and 2" approximation — outs × 2 for one card to come, outs × 4 for two cards to come (capped at 100%) — not exact enumeration. Fast and close enough for this use case; a future version could swap in exact combinatorics.
- **Board sizes supported**: 0 (preflop), 3 (flop), 4 (turn), 5 (river).
- **Pot odds recommendation**: on the flop/turn with a bet to call, compares draw equity (from outs) against the equity pot odds require. A made flush or better skips the equity math and recommends raising for value instead, since outs-to-improve-further isn't really the relevant question once you've already made a strong hand.
- **Multiway adjustment**: `num_opponents` discounts equity (raw equity ÷ opponents) to reflect that completing a draw doesn't guarantee winning when more players are live. This is a simple heuristic, not real multiway equity — accurate multiway calculation needs opponent range modeling, which is out of scope here.
- **Board danger signals**: flags paired boards (full house/quads risk), 3+ cards of one suit (flush risk), and tightly-connected ranks (straight risk) — but only the ones still relevant given your own hand. A made flush always implies the board has 3+ suited cards (you only hold 2 hole cards, so the board must supply the rest) — that's mathematically guaranteed, not new information, so it's suppressed once you've made the flush. The same logic applies to a made straight and the "connected board" signal. This is still just board-texture pattern matching, not actual opponent-range modeling — it can't know what anyone is actually holding.
- **No opponent modeling**: every recommendation here is based only on your own cards and the board. It has no idea what your opponents might hold, can't read betting patterns, and the equity numbers are heads-up approximations even when discounted for multiple opponents. A genuinely opponent-aware tool would need real range modeling — a meaningfully bigger project than this one.
