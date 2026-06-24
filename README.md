# Poker Hand Analyzer

Given a Texas Hold'em hand (hole cards + community board), this tool reports:

- The current best 5-card hand
- Outs — cards that would meaningfully improve the hand (two pair or better)
- Odds of improving on the next card / by the river (rule of 4 and 2)
- A plain-English strength label (preflop starting-hand quality, or made-hand/draw strength postflop)

Input and output are JSON. The same `analyze()` function is exposed three ways: a CLI script, a test suite, and an HTTP API.

## Project layout

| File | Purpose |
|---|---|
| `cards.py` | Card parsing, deck generation, validation (format + duplicates) |
| `evaluator.py` | Scores any 5+ card combination into a poker hand rank |
| `analyzer.py` | Combines evaluation + outs + odds into the JSON result |
| `main.py` | CLI entry point |
| `api.py` | FastAPI HTTP wrapper |
| `test_analyzer.py` | Pytest suite |
| `Dockerfile` | Container build for the API |

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### CLI

```bash
python main.py example_input.json
```

or pass JSON inline (bash):

```bash
python main.py '{"hole_cards": ["Ah", "Kh"], "board": ["Qh", "Jh", "2c"]}'
```

### HTTP API

```bash
python -m uvicorn api:app --reload
```

Then POST to `http://127.0.0.1:8000/analyze`:

```json
{"hole_cards": ["Ah", "Kh"], "board": ["Qh", "Jh", "2c"]}
```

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

Input — `Ah Kh` on a `Qh Jh 2c` flop (nut flush draw + open-ended straight draw):

```json
{
  "current_hand": "High Card",
  "outs": 12,
  "out_cards": ["2h", "3h", "4h", "5h", "6h", "7h", "8h", "9h", "Ts", "Th", "Td", "Tc"],
  "improve_chance": {"next_card": "24.0%", "by_river": "48.0%"},
  "hand_strength": "Strong draw"
}
```

## Design notes

- **Outs definition**: only cards that improve the hand to two pair or better count as outs. A card that merely turns "high card" into "one pair" isn't counted — that matches how outs are conventionally discussed in poker strategy, even though it's a simplification.
- **Odds**: uses the standard "rule of 4 and 2" approximation (outs × 4 for two cards to come, outs × 2 for one card), not exact enumeration. Fast and close enough for this use case; a future version could swap in exact combinatorics.
- **Board sizes supported**: 0 (preflop), 3 (flop), 4 (turn), 5 (river).
