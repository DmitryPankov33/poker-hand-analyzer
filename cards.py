"""Card parsing and deck utilities."""

RANKS = "23456789TJQKA"
SUITS = "shdc"  # spades, hearts, diamonds, clubs
RANK_VALUES = {r: i + 2 for i, r in enumerate(RANKS)}


def parse_card(card: str) -> tuple[int, str]:
    """Parse a card like 'Ah' into (rank_value, suit)."""
    card = card.strip()
    rank_char, suit_char = card[:-1].upper(), card[-1].lower()
    if rank_char not in RANK_VALUES or suit_char not in SUITS:
        raise ValueError(f"Invalid card: {card}")
    return RANK_VALUES[rank_char], suit_char


def full_deck() -> list[str]:
    return [r + s for r in RANKS for s in SUITS]


def remaining_deck(used_cards: list[str]) -> list[str]:
    used = {c.strip() for c in used_cards}
    return [c for c in full_deck() if c not in used]


def normalize_card(card: str) -> str:
    """Validate a card string and return its canonical form, e.g. 'ah' -> 'Ah'."""
    rank, suit = parse_card(card)
    rank_char = RANKS[rank - 2]
    return rank_char + suit


def validate_cards(cards: list[str]) -> list[str]:
    """Validate a list of card strings: checks format and rejects duplicates.
    Returns the cards in canonical form."""
    normalized = [normalize_card(c) for c in cards]
    seen = set()
    for c in normalized:
        if c in seen:
            raise ValueError(f"Duplicate card: {c}")
        seen.add(c)
    return normalized
