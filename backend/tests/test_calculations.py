from app.main import market_calculation

def test_market_normalizes_to_one():
    result = market_calculation(1.85, 3.75, 4.20)
    assert abs(result["normalized_total"] - 1.0) < 1e-10
    assert result["overround"] > 0

def test_example_probabilities():
    result = market_calculation(1.85, 3.75, 4.20)
    assert round(result["implied_probabilities"]["home"] * 100, 1) == 54.1
    assert round(result["overround_percent"], 1) == 4.5
