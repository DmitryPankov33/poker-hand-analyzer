import pytest

from analyzer import analyze
from evaluator import best_hand, hand_name
from cards import parse_card, validate_cards


# --- Hand evaluation ---

def test_flush():
    cards = [parse_card(c) for c in ["Ah", "Kh", "Qh", "Jh", "9h"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Flush"


def test_straight():
    cards = [parse_card(c) for c in ["Th", "Js", "Qd", "Kc", "Ah"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Straight"


def test_wheel_straight_ace_low():
    cards = [parse_card(c) for c in ["Ah", "2s", "3d", "4c", "5h"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Straight"


def test_full_house():
    cards = [parse_card(c) for c in ["7c", "7d", "7h", "Kd", "Kc"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Full House"


def test_four_of_a_kind():
    cards = [parse_card(c) for c in ["9c", "9d", "9h", "9s", "2c"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Four of a Kind"


def test_best_of_seven_picks_best_five():
    # Hole 7c7d, board 7h Kd 2s 9c 9s -> full house (sevens over nines)
    cards = [parse_card(c) for c in ["7c", "7d", "7h", "Kd", "2s", "9c", "9s"]]
    category, _ = best_hand(cards)
    assert hand_name(category) == "Full House"


# --- Outs / odds ---

def test_flush_and_straight_draw_outs():
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"])
    assert result["outs"] == 12
    assert result["improve_chance"]["next_card"] == "24.0%"
    assert result["improve_chance"]["by_river"] == "48.0%"


def test_trips_to_boat_or_quads_outs_on_turn():
    result = analyze(["7c", "7d"], ["7h", "Kd", "2s", "9c"])
    assert result["outs"] == 10
    assert result["improve_chance"]["next_card"] == "20.0%"  # rule of 2: 10 outs * 2, one card to come
    assert "by_river" not in result["improve_chance"]


def test_river_has_no_outs():
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c", "3d", "9h"])
    assert result["outs"] == 0
    assert result["improve_chance"] == {}
    assert result["current_hand"] == "Flush"


# --- Preflop ---

def test_preflop_pocket_aces_is_premium():
    result = analyze(["Ah", "Ad"], [])
    assert result["current_hand"] == "Preflop"
    assert result["hand_strength"] == "Premium starting hand"


def test_preflop_low_unconnected_is_speculative():
    result = analyze(["7c", "2d"], [])
    assert result["hand_strength"] == "Speculative starting hand"


# --- Validation ---

def test_invalid_card_string_raises():
    with pytest.raises(ValueError):
        analyze(["Zz", "Kh"], [])


def test_duplicate_card_in_hole_raises():
    with pytest.raises(ValueError):
        analyze(["Ah", "Ah"], [])


def test_duplicate_card_between_hole_and_board_raises():
    with pytest.raises(ValueError):
        analyze(["Ah", "Kh"], ["Ah", "Jh", "2c"])


def test_wrong_number_of_hole_cards_raises():
    with pytest.raises(ValueError):
        analyze(["Ah"], ["Qh", "Jh", "2c"])


def test_wrong_number_of_board_cards_raises():
    with pytest.raises(ValueError):
        analyze(["Ah", "Kh"], ["Qh", "Jh"])


def test_card_normalization_is_case_insensitive():
    assert validate_cards(["ah", "KH"]) == ["Ah", "Kh"]


# --- Fold/call/raise recommendation ---

def test_recommends_fold_when_equity_below_pot_odds():
    # 12 outs on the flop = 48% equity. Required equity here is 200/(100+200) = 66.7%.
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=200)
    assert result["recommendation"]["action"] == "Fold"


def test_recommends_call_when_equity_beats_pot_odds():
    # Same 48% equity draw, but a cheap bet: required equity = 20/(100+20) = 16.7%.
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=20)
    assert result["recommendation"]["action"] == "Call"


def test_recommends_raise_with_made_flush_regardless_of_outs():
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "9h"], pot_size=100, bet_to_call=20)
    assert result["current_hand"] == "Flush"
    assert result["recommendation"]["action"] == "Raise"


def test_recommends_check_when_no_bet_to_call():
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=0)
    assert result["recommendation"]["action"] == "Check"


def test_falls_back_to_strength_when_no_betting_info_given():
    result = analyze(["Ah", "Ad"], [])
    assert result["recommendation"]["action"] == "Raise"
    assert "hand strength" in result["recommendation"]["reasoning"]


def test_paired_board_downgrades_flush_raise_to_call():
    # Ts Qs hole + As Ks 6s 6d board = a flush, but the board pairs the 6s -> full house risk.
    result = analyze(["Ts", "Qs"], ["As", "Ks", "6s", "6d"], pot_size=500, bet_to_call=450)
    assert result["current_hand"] == "Flush"
    assert result["recommendation"]["action"] == "Call"
    assert "full house" in result["recommendation"]["reasoning"]


def test_unpaired_flush_board_does_not_warn_about_its_own_suit():
    # A made flush always implies 3+ board cards of that suit — that alone isn't a new warning.
    result = analyze(["Ah", "Kh"], ["Qh", "Jh", "9h"], pot_size=100, bet_to_call=20)
    assert result["recommendation"].get("board_warnings") is None
    assert result["recommendation"]["action"] == "Raise"


def test_unpaired_straight_board_does_not_warn_about_its_own_connectivity():
    # A made straight always implies 3+ board ranks crammed into a tight span — same
    # tautology as the flush case, just for "connected" instead of "flush_suit".
    result = analyze(["2c", "3d"], ["4h", "5s", "6c"], pot_size=100, bet_to_call=20)
    assert result["current_hand"] == "Straight"
    assert result["recommendation"].get("board_warnings") is None


def test_flush_possible_warns_a_straight_holder():
    # A straight loses to a flush, so a 3+ suited board is a real threat here (unlike for a flush holder).
    result = analyze(["2c", "3d"], ["4h", "5h", "6h"], pot_size=100, bet_to_call=20)
    assert result["current_hand"] == "Straight"
    warnings = result["recommendation"].get("board_warnings", [])
    assert any("flush" in w for w in warnings)


def test_pot_size_and_bet_must_be_given_together():
    with pytest.raises(ValueError):
        analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100)


def test_more_opponents_discounts_equity_and_can_flip_call_to_fold():
    # 48% raw equity, required 16.7% (pot=100, bet=20) -> Call heads-up...
    heads_up = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=20, num_opponents=1)
    assert heads_up["recommendation"]["action"] == "Call"
    # ...but with 3 opponents, discounted equity (48/3=16%) drops just below 16.7% required -> Fold.
    multiway = analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=20, num_opponents=3)
    assert multiway["recommendation"]["action"] == "Fold"


def test_invalid_num_opponents_raises():
    with pytest.raises(ValueError):
        analyze(["Ah", "Kh"], ["Qh", "Jh", "2c"], pot_size=100, bet_to_call=20, num_opponents=0)
