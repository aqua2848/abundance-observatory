import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pipeline.collectors import world_bank
from pipeline.models import Observation, ObservationStatus, VerificationStatus


def make_observation(value: float, revision: int = 1) -> Observation:
    return Observation(
        observation_id=f"sample:JP:2024:r{revision}",
        indicator_id="sample",
        region="JP",
        observation_period="2024",
        value=value,
        unit="%",
        retrieved_at=datetime(2026, 12, 4, tzinfo=UTC),
        source_id="world_bank_wdi",
        source_url="https://api.worldbank.org/v2/country/JPN/indicator/TEST?format=json",
        source_organization="Test source",
        source_license=world_bank.SOURCE_LICENSE,
        source_last_updated="2026-11-11",
        status=ObservationStatus.OBSERVED,
        verification_status=VerificationStatus.REPORTED,
    )


def test_merge_history_appends_changed_values_and_skips_identical_values():
    original = make_observation(50)
    history = world_bank.merge_history([original], [make_observation(51)])

    assert len(history) == 2
    assert history[0] == original
    assert history[1].value == 51
    assert history[1].revision == 2
    assert history[1].observation_id == "sample:JP:2024:r2"
    assert world_bank.merge_history(history, [make_observation(51)]) == history


def test_fetch_uses_latest_non_null_value_and_keeps_zero_as_a_real_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    config_path = tmp_path / "indicators.json"
    config_path.write_text(
        json.dumps(
            {
                "indicators": [
                    {
                        "id": "sample",
                        "source_indicator_id": "TEST.CODE",
                        "unit": "%",
                        "source_id": "world_bank_wdi",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    def fake_request(url: str):
        if "/country/" not in url:
            return [
                {},
                [
                    {
                        "source": {"value": "World Development Indicators"},
                        "sourceOrganization": "Test source",
                    }
                ],
            ]
        return [
            {"pages": 1, "lastupdated": "2026-11-11"},
            [
                {"countryiso3code": "JPN", "date": "2024", "value": 0},
                {"countryiso3code": "USA", "date": "2024", "value": 12.5},
                {"countryiso3code": "WLD", "date": "2024", "value": None},
                {"countryiso3code": "WLD", "date": "2023", "value": 10},
            ],
        ]

    monkeypatch.setattr(world_bank, "request_json", fake_request)
    observations = world_bank.fetch_observations(config_path)

    assert [(item.region, item.observation_period, item.value) for item in observations] == [
        ("JP", "2024", 0.0),
        ("US", "2024", 12.5),
        ("WLD", "2023", 10.0),
    ]


def test_gini_collector_filters_source_and_preserves_japan_region(tmp_path, monkeypatch):
    config_path = tmp_path / "indicators.json"
    config_path.write_text(json.dumps({"indicators": [{
        "id": "gini_index", "source_indicator_id": "SI.POV.GINI",
        "unit": "Gini index (0–100)", "source_id": "world_bank_pip_gini",
        "regions": ["JPN"], "output_regions": {"JPN": "JPN"},
        "source_license": "CC BY 4.0 with World Bank dataset additional terms",
    }, {
        "id": "other", "source_indicator_id": "OTHER", "unit": "x",
        "source_id": "not_world_bank",
    }]}))

    def fake_request(url: str):
        if "/country/" not in url:
            return [{}, [{"source": {"value": "World Development Indicators"},
                         "sourceOrganization": "World Bank, Poverty and Inequality Platform"}]]
        return [{"pages": 1, "lastupdated": "2026-11-11"}, [
            {"countryiso3code": "JPN", "date": "2020", "value": 32.3},
            {"countryiso3code": "USA", "date": "2021", "value": 41.8},
        ]]

    monkeypatch.setattr(world_bank, "request_json", fake_request)
    observations = world_bank.fetch_observations(config_path, "world_bank_pip_gini")
    assert [(row.region, row.observation_period, row.value) for row in observations] == [
        ("JPN", "2020", 32.3)
    ]
    assert observations[0].source_organization == "World Bank, Poverty and Inequality Platform"
    assert observations[0].source_license.startswith("CC BY 4.0")


def test_collection_failure_does_not_change_existing_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    output_path = tmp_path / "observations.json"
    config_path = tmp_path / "indicators.json"
    original = json.dumps([make_observation(50).model_dump(mode="json")])
    output_path.write_text(original, encoding="utf-8")

    def fail_fetch(_config_path: Path, *_args):
        raise world_bank.CollectionError("test network error")

    monkeypatch.setattr(world_bank, "fetch_observations", fail_fetch)
    with pytest.raises(world_bank.CollectionError):
        world_bank.collect(output_path, config_path)

    assert output_path.read_text(encoding="utf-8") == original
