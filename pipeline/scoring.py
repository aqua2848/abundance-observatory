from dataclasses import dataclass
from math import cbrt, isfinite
from typing import Any


@dataclass(frozen=True)
class ScoreResult:
    score: float | None
    coverage: float | None
    reason: str | None = None


def weighted_score(
    indicators: list[tuple[float | None, float, bool]], minimum_coverage: float
) -> ScoreResult:
    """Score (value, weight, normalized) indicators without treating missing as zero."""
    if not 0 <= minimum_coverage <= 1:
        raise ValueError("minimum_coverage must be between 0 and 1")
    if any(weight < 0 or not isfinite(weight) for _, weight, _ in indicators):
        raise ValueError("indicator weights must be finite and non-negative")

    eligible = [(value, weight) for value, weight, normalized in indicators if normalized]
    denominator = sum(weight for _, weight in eligible)
    if denominator <= 0:
        return ScoreResult(None, None, "no indicators have defensible normalization")

    available = [
        (value, weight)
        for value, weight in eligible
        if value is not None and isfinite(value)
    ]
    coverage = sum(weight for _, weight in available) / denominator
    if coverage < minimum_coverage:
        return ScoreResult(None, coverage, "data coverage is below the configured minimum")

    available_weight = sum(weight for _, weight in available)
    if available_weight <= 0:
        return ScoreResult(None, coverage, "no fresh observed values are available")
    if any(value is not None and not 0 <= value <= 100 for value, _ in available):
        raise ValueError("normalized indicator values must be between 0 and 100")
    score = sum(value * weight for value, weight in available if value is not None)
    return ScoreResult(score / available_weight, coverage)


def normalize_linear(
    value: float, baseline: float, target: float, direction: str
) -> float:
    """Normalize one value to [0, 100] with explicit bounds and direction."""
    if not all(isfinite(number) for number in (value, baseline, target)):
        raise ValueError("normalization values must be finite")
    if baseline == target:
        raise ValueError("normalization baseline and target must differ")
    if direction == "higher_is_better":
        score = (value - baseline) / (target - baseline) * 100
    elif direction == "lower_is_better":
        score = (baseline - value) / (baseline - target) * 100
    else:
        raise ValueError("direction must be higher_is_better or lower_is_better")
    return min(100.0, max(0.0, score))


def observation_is_fresh(period: str, current_year: int, freshness_limit_years: int) -> bool:
    """Evaluate annual observation age without using retrieval date as a proxy."""
    if freshness_limit_years < 0 or not period.isdigit():
        return False
    age = current_year - int(period)
    return 0 <= age <= freshness_limit_years


def latest_observation(
    observations: list[dict[str, Any]], indicator_id: str, region: str
) -> dict[str, Any] | None:
    """Return the newest non-demo record, preferring the highest revision."""
    candidates = [
        item
        for item in observations
        if item.get("indicator_id") == indicator_id
        and item.get("region") == region
        and item.get("status") == "observed"
        and item.get("is_demo") is not True
        and item.get("value") is not None
        and str(item.get("observation_period", "")).isdigit()
    ]
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda item: (
            int(item["observation_period"]),
            int(item.get("revision", 1)),
        ),
    )


def score_axis(
    observations: list[dict[str, Any]],
    indicator_catalog: list[dict[str, Any]],
    axis: str,
    region: str,
    current_year: int,
    minimum_coverage: float,
) -> tuple[ScoreResult, list[str], int]:
    """Score one axis only when every configured indicator has explicit evidence."""
    eligible = [
        item
        for item in indicator_catalog
        if item.get("score_eligible") is True and item.get("axis") == axis
    ]
    if not eligible:
        return ScoreResult(None, None, "no score-eligible indicators are configured"), [], 0

    for indicator in eligible:
        normalization = indicator.get("normalization", {})
        if (
            normalization.get("status") != "enabled"
            or any(normalization.get(key) is None for key in ("baseline", "target", "direction"))
            or not normalization.get("evidence")
            or indicator.get("weight") is None
            or not indicator.get("definition")
            or not indicator.get("unit")
            or not indicator.get("regions")
            or not indicator.get("source_id")
            or not indicator.get("source_organization")
            or not indicator.get("update_cadence")
            or not isinstance(indicator.get("freshness_limit_years"), int)
            or not indicator.get("reuse", {}).get("license")
            or not indicator.get("reuse", {}).get("attribution")
        ):
            return (
                ScoreResult(None, None, f"scoring evidence is incomplete for {indicator['id']}"),
                [],
                len(eligible),
            )

    score_inputs: list[tuple[float | None, float, bool]] = []
    observation_ids: list[str] = []
    for indicator in eligible:
        record = latest_observation(observations, indicator["id"], region)
        normalized_value: float | None = None
        if record and observation_is_fresh(
            str(record["observation_period"]),
            current_year,
            int(indicator["freshness_limit_years"]),
        ):
            normalization = indicator["normalization"]
            normalized_value = normalize_linear(
                float(record["value"]),
                float(normalization["baseline"]),
                float(normalization["target"]),
                str(normalization["direction"]),
            )
            if record.get("observation_id"):
                observation_ids.append(str(record["observation_id"]))
        score_inputs.append((normalized_value, float(indicator["weight"]), True))

    return weighted_score(score_inputs, minimum_coverage), observation_ids, len(eligible)


def geometric_ati(scores: tuple[float | None, float | None, float | None]) -> float | None:
    """Return ATI only when all three validated axis scores are available."""
    if any(score is None for score in scores):
        return None
    values = tuple(score for score in scores if score is not None)
    if any(not isfinite(score) or not 0 <= score <= 100 for score in values):
        raise ValueError("axis scores must be finite and between 0 and 100")
    if 0 in values:
        return 0.0
    return cbrt(values[0] * values[1] * values[2])
