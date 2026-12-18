
from typing import Dict
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

app = FastAPI(
    title="QuantEdge API",
    version="0.2.0",
    description="Manual football odds analysis — multi-outcome MVP."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTCOMES = ("home", "draw", "away")


class MarketRequest(BaseModel):
    home_odds: float = Field(gt=1.0)
    draw_odds: float = Field(gt=1.0)
    away_odds: float = Field(gt=1.0)


class AnalysisRequest(MarketRequest):
    selection: str
    model_probability: float = Field(gt=0.0, lt=1.0)
    bankroll: float = Field(gt=0.0)
    kelly_fraction: float = Field(default=0.25, gt=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_selection(self):
        if self.selection not in OUTCOMES:
            raise ValueError("selection must be home, draw, or away")
        return self


class MultiAnalysisRequest(MarketRequest):
    model_probabilities: Dict[str, float]
    bankroll: float = Field(gt=0.0)
    kelly_fraction: float = Field(default=0.25, gt=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_probabilities(self):
        if set(self.model_probabilities.keys()) != set(OUTCOMES):
            raise ValueError(
                "model_probabilities must contain home, draw and away"
            )

        probabilities = list(self.model_probabilities.values())

        if any(p < 0 or p > 1 for p in probabilities):
            raise ValueError("Each probability must be between 0 and 1.")

        if abs(sum(probabilities) - 1.0) > 0.0001:
            raise ValueError("Model probabilities must sum to 100%.")

        return self


def market_calculation(home: float, draw: float, away: float):
    odds = {
        "home": home,
        "draw": draw,
        "away": away,
    }

    raw = {key: 1.0 / value for key, value in odds.items()}
    total = sum(raw.values())
    normalized = {key: value / total for key, value in raw.items()}

    return {
        "odds": odds,
        "implied_probabilities": raw,
        "overround": total - 1.0,
        "overround_percent": (total - 1.0) * 100.0,
        "normalized_probabilities": normalized,
        "normalized_total": sum(normalized.values()),
    }


def project_to_simplex(values, max_total=0.95):
    """Project non-negative values onto a capped simplex."""
    values = [max(0.0, v) for v in values]

    if sum(values) <= max_total:
        return values

    ordered = sorted(values, reverse=True)
    cumulative = 0.0
    theta = 0.0

    for index, value in enumerate(ordered, start=1):
        cumulative += value
        candidate = (cumulative - max_total) / index

        if index == len(ordered) or ordered[index] <= candidate:
            theta = candidate
            break

    return [max(0.0, v - theta) for v in values]


def portfolio_objective(stakes, probabilities, odds):
    total_stake = sum(stakes)
    wealth = [
        1.0 - total_stake + odds[i] * stakes[i]
        for i in range(3)
    ]

    if any(value <= 0 for value in wealth):
        return float("-inf")

    return sum(
        probabilities[i] * __import__("math").log(wealth[i])
        for i in range(3)
    )



def multi_outcome_kelly(probabilities, odds, eligible):
    """
    Multi-outcome Kelly optimization.
    Only positive-EV outcomes are eligible for staking.
    """
    stakes = [0.0, 0.0, 0.0]

    if not eligible:
        return {
            OUTCOMES[i]: 0.0 for i in range(3)
        }

    active_stakes = [0.0 for _ in eligible]

    for _ in range(10000):
        total = sum(active_stakes)

        wealth = [
            1.0 - total + odds[i] * (
                active_stakes[eligible.index(i)]
                if i in eligible else 0.0
            )
            for i in range(3)
        ]

        gradient = []

        for j in eligible:
            value = 0.0

            for i in range(3):
                derivative = odds[i] - 1.0 if i == j else -1.0
                value += probabilities[i] * derivative / wealth[i]

            gradient.append(value)

        current = portfolio_objective(
            stakes, probabilities, odds
        )

        candidate = project_to_simplex(
            [
                active_stakes[k] + 0.1 * gradient[k]
                for k in range(len(eligible))
            ]
        )

        candidate_stakes = [0.0, 0.0, 0.0]

        for k, index in enumerate(eligible):
            candidate_stakes[index] = candidate[k]

        change = max(
            abs(candidate[k] - active_stakes[k])
            for k in range(len(eligible))
        )

        active_stakes = candidate

        for k, index in enumerate(eligible):
            stakes[index] = active_stakes[k]

        if change < 1e-10:
            break

    return {
        OUTCOMES[i]: stakes[i] for i in range(3)
    }

    """
    Maximize expected logarithmic bankroll growth for
    mutually exclusive 1X2 outcomes.

    Returns full-Kelly fractions for home, draw and away.
    """
    stakes = [0.0, 0.0, 0.0]

    for _ in range(10000):
        total = sum(stakes)
        wealth = [
            1.0 - total + odds[i] * stakes[i]
            for i in range(3)
        ]

        gradient = []

        for j in range(3):
            value = 0.0

            for i in range(3):
                derivative = odds[i] - 1.0 if i == j else -1.0
                value += probabilities[i] * derivative / wealth[i]

            gradient.append(value)

        current = portfolio_objective(stakes, probabilities, odds)
        step = 1.0
        accepted = False

        while step > 1e-12:
            candidate = project_to_simplex(
                [stakes[i] + step * gradient[i] for i in range(3)]
            )

            direction = [
                candidate[i] - stakes[i] for i in range(3)
            ]

            directional_gain = sum(
                gradient[i] * direction[i] for i in range(3)
            )

            new_value = portfolio_objective(
                candidate, probabilities, odds
            )

            if (
                new_value >= current + 1e-4 * directional_gain
                and new_value >= current
            ):
                accepted = True
                break

            step *= 0.5

        if not accepted:
            break

        change = max(
            abs(candidate[i] - stakes[i]) for i in range(3)
        )
        stakes = candidate

        if change < 1e-10:
            break

    return {
        OUTCOMES[i]: stakes[i] for i in range(3)
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "quantedge-api",
        "version": "0.2.0"
    }


@app.post("/api/market")
def analyze_market(request: MarketRequest):
    return market_calculation(
        request.home_odds,
        request.draw_odds,
        request.away_odds
    )


@app.post("/api/analyze")
def analyze(request: AnalysisRequest):
    market = market_calculation(
        request.home_odds,
        request.draw_odds,
        request.away_odds
    )

    odds = market["odds"][request.selection]
    market_probability = market["normalized_probabilities"][request.selection]
    p = request.model_probability

    ev = p * odds - 1.0
    full_kelly = max(0.0, ev / (odds - 1.0))
    recommended_fraction = full_kelly * request.kelly_fraction
    stake = request.bankroll * recommended_fraction

    return {
        **market,
        "selection": request.selection,
        "selected_odds": odds,
        "break_even_probability": 1.0 / odds,
        "market_probability": market_probability,
        "model_probability": p,
        "probability_edge": p - market_probability,
        "expected_value": ev,
        "expected_value_percent": ev * 100.0,
        "full_kelly_fraction": full_kelly,
        "applied_kelly_fraction": request.kelly_fraction,
        "stake_fraction": recommended_fraction,
        "suggested_stake": stake,
        "note": "Illustrative calculation only. Model probability is user-supplied."
    }


@app.post("/api/analyze-all")

@app.post("/api/analyze-all")
def analyze_all(request: MultiAnalysisRequest):
    market = market_calculation(
        request.home_odds,
        request.draw_odds,
        request.away_odds
    )

    odds = market["odds"]
    model = request.model_probabilities

    probabilities = [model[key] for key in OUTCOMES]
    odds_list = [odds[key] for key in OUTCOMES]

    # Calculate EV for all outcomes
    expected_values = {
        key: model[key] * odds[key] - 1.0
        for key in OUTCOMES
    }

    # Only positive-EV outcomes can receive stakes
    eligible = [
        i for i, key in enumerate(OUTCOMES)
        if expected_values[key] > 0
    ]

    full_kelly = multi_outcome_kelly(
        probabilities,
        odds_list,
        eligible
    )

    applied_kelly = {
        key: full_kelly[key] * request.kelly_fraction
        for key in OUTCOMES
    }

    results = {}

    for key in OUTCOMES:
        p = model[key]
        odd = odds[key]
        market_probability = market["normalized_probabilities"][key]
        ev = expected_values[key]

        results[key] = {
            "odds": odd,
            "model_probability": p,
            "market_probability": market_probability,
            "break_even_probability": 1.0 / odd,
            "probability_edge": p - market_probability,
            "expected_value": ev,
            "expected_value_percent": ev * 100.0,
            "full_kelly_fraction": full_kelly[key],
            "applied_kelly_fraction": applied_kelly[key],
            "suggested_stake": request.bankroll * applied_kelly[key],
        }

    ranked = sorted(
        OUTCOMES,
        key=lambda key: results[key]["expected_value"],
        reverse=True
    )

    positive_outcomes = [
        key for key in OUTCOMES
        if expected_values[key] > 0
    ]

    total_stake_fraction = sum(applied_kelly.values())

    return {
        **market,
        "model_probabilities": model,
        "results": results,
        "ranking": ranked,
        "positive_ev_outcomes": positive_outcomes,
        "best_value": ranked[0] if positive_outcomes else None,
        "bankroll": request.bankroll,
        "kelly_fraction": request.kelly_fraction,
        "total_stake_fraction": total_stake_fraction,
        "total_suggested_stake": request.bankroll * total_stake_fraction,
        "remaining_bankroll": request.bankroll * (1.0 - total_stake_fraction),
        "note": (
            "Only positive-EV outcomes are eligible for staking. "
            "Educational calculation only; model probabilities are user-supplied."
        )
    }

    market = market_calculation(
        request.home_odds,
        request.draw_odds,
        request.away_odds
    )

    odds = market["odds"]
    model = request.model_probabilities

    full_kelly = multi_outcome_kelly(
        [model[key] for key in OUTCOMES],
        [odds[key] for key in OUTCOMES]
    )

    applied_kelly = {
        key: full_kelly[key] * request.kelly_fraction
        for key in OUTCOMES
    }

    results = {}

    for key in OUTCOMES:
        p = model[key]
        odd = odds[key]
        market_probability = market["normalized_probabilities"][key]
        ev = p * odd - 1.0

        results[key] = {
            "odds": odd,
            "model_probability": p,
            "market_probability": market_probability,
            "break_even_probability": 1.0 / odd,
            "probability_edge": p - market_probability,
            "expected_value": ev,
            "expected_value_percent": ev * 100.0,
            "full_kelly_fraction": full_kelly[key],
            "applied_kelly_fraction": applied_kelly[key],
            "suggested_stake": request.bankroll * applied_kelly[key],
        }

    ranked = sorted(
        OUTCOMES,
        key=lambda key: results[key]["expected_value"],
        reverse=True
    )

    total_stake_fraction = sum(applied_kelly.values())

    return {
        **market,
        "model_probabilities": model,
        "results": results,
        "ranking": ranked,
        "best_value": ranked[0] if results[ranked[0]]["expected_value"] > 0 else None,
        "bankroll": request.bankroll,
        "kelly_fraction": request.kelly_fraction,
        "total_stake_fraction": total_stake_fraction,
        "total_suggested_stake": request.bankroll * total_stake_fraction,
        "remaining_bankroll": request.bankroll * (1.0 - total_stake_fraction),
        "note": (
            "Educational calculation only. Probabilities are user-supplied. "
            "Kelly optimization does not guarantee profit."
        )
    }
