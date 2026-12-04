import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from pydantic import ValidationError

from pipeline.models import Observation
from pipeline.scoring import geometric_ati, normalize_linear, score_axis, weighted_score


def observation(**updates: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "indicator_id": "labor_hours",
        "region": "JP",
        "observation_period": "2026-01",
        "value": None,
        "unit": "hours",
        "published_at": None,
        "retrieved_at": datetime(2026, 11, 30, tzinfo=UTC).isoformat(),
        "source_id": "example_source",
        "source_url": None,
        "status": "not_collected",
        "verification_status": "unknown",
        "revision": 1,
    }
    payload.update(updates)
    return payload


def test_observed_record_requires_a_value() -> None:
    with pytest.raises(ValidationError):
        Observation.model_validate(observation(status="observed"))


def test_missing_record_cannot_be_filled_with_zero() -> None:
    with pytest.raises(ValidationError):
        Observation.model_validate(observation(value=0))


def test_non_demo_observation_validates() -> None:
    record = Observation.model_validate(observation(value=35, status="observed"))
    assert record.value == 35


def test_demo_observation_requires_context() -> None:
    with pytest.raises(ValidationError):
        Observation.model_validate(observation(value=35, status="observed", is_demo=True))


def test_score_coverage_and_missing_data() -> None:
    result = weighted_score([(80, 1, True), (None, 1, True)], minimum_coverage=0.75)
    assert result.score is None
    assert result.coverage == 0.5


def test_missing_inputs_never_become_a_score_even_when_minimum_coverage_is_zero() -> None:
    result = weighted_score([(None, 1, True)], minimum_coverage=0)
    assert result.score is None
    assert result.coverage == 0
    assert result.reason == "no fresh observed values are available"


def test_unnormalized_indicator_is_excluded() -> None:
    result = weighted_score([(92, 1, False)], minimum_coverage=0)
    assert result.score is None
    assert result.reason == "no indicators have defensible normalization"


def test_weighted_score() -> None:
    result = weighted_score([(40, 1, True), (80, 3, True)], minimum_coverage=1)
    assert result.score == 70
    assert result.coverage == 1


def test_normalization_uses_explicit_bounds_and_clamps_to_range() -> None:
    assert normalize_linear(50, 0, 100, "higher_is_better") == 50
    assert normalize_linear(50, 100, 0, "lower_is_better") == 50
    assert normalize_linear(110, 0, 100, "higher_is_better") == 100


def test_axis_scoring_requires_complete_indicator_metadata_and_fresh_data() -> None:
    indicator = {
        "id": "sample_access",
        "axis": "social",
        "definition": "Share of population with access",
        "unit": "%",
        "regions": ["JP"],
        "source_id": "test_source",
        "source_organization": "Test organization",
        "update_cadence": "annual",
        "freshness_limit_years": 3,
        "weight": 1,
        "score_eligible": True,
        "normalization": {
            "status": "enabled",
            "baseline": 0,
            "target": 100,
            "direction": "higher_is_better",
            "evidence": "documented test fixture",
        },
        "reuse": {"license": "CC BY 4.0", "attribution": "Test source"},
    }
    observed = [{
        "indicator_id": "sample_access",
        "region": "JP",
        "observation_period": "2024",
        "value": 80,
        "status": "observed",
        "is_demo": False,
        "revision": 1,
        "observation_id": "sample_access:JP:2024:r1",
    }]

    result, input_ids, eligible_count = score_axis(
        observed, [indicator], "social", "JP", 2026, minimum_coverage=1
    )
    assert result.score == 80
    assert result.coverage == 1
    assert input_ids == ["sample_access:JP:2024:r1"]
    assert eligible_count == 1

    stale = [dict(observed[0], observation_period="2022")]
    stale_result, stale_ids, _ = score_axis(
        stale, [indicator], "social", "JP", 2026, minimum_coverage=1
    )
    assert stale_result.score is None
    assert stale_result.coverage == 0
    assert stale_ids == []


def test_ati_requires_all_three_axes() -> None:
    assert geometric_ati((50, 80, None)) is None


def test_ati_uses_geometric_mean() -> None:
    assert geometric_ati((8, 27, 64)) == pytest.approx(24)


def test_score_rejects_out_of_range_normalized_value() -> None:
    with pytest.raises(ValueError, match="between 0 and 100"):
        weighted_score([(110, 1, True)], minimum_coverage=1)


def test_empty_mvp_observation_file_matches_json_schema() -> None:
    root = Path(__file__).parents[1]
    schema = json.loads((root / "schemas/observation.schema.json").read_text(encoding="utf-8"))
    data = json.loads((root / "data/observations/mvp.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    assert list(validator.iter_errors(data)) == []


def test_observation_schema_rejects_inferred_zero_for_missing_data() -> None:
    root = Path(__file__).parents[1]
    schema = json.loads((root / "schemas/observation.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = list(validator.iter_errors({
        "indicator_id": "example",
        "region": "JP",
        "observation_period": "2026-11",
        "value": 0,
        "unit": "hours",
        "source_id": "source",
        "status": "not_collected",
    }))
    assert errors
