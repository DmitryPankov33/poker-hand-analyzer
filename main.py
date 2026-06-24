"""JSON in, JSON out entry point.

Usage:
    python main.py example_input.json     # path to a JSON file
    python main.py '{"hole_cards": ["Ah", "Kh"], "board": ["Qh", "Jh", "2c"]}'  # inline JSON (bash)
"""

import json
import os
import sys

from analyzer import analyze


def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if os.path.isfile(arg):
            with open(arg, "r") as f:
                raw_input = f.read()
        else:
            raw_input = arg
    else:
        raw_input = sys.stdin.read()

    try:
        data = json.loads(raw_input)
        result = analyze(
            data["hole_cards"],
            data.get("board", []),
            data.get("pot_size"),
            data.get("bet_to_call"),
            data.get("num_opponents", 1),
        )
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
