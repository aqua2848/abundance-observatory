"""Synthetic, offline checks for deterministic Phase 8D-4B planning IDs."""

from scripts.build_8d4b_observation_plan import CUTOFFS, MODES, PLAN_STATES, deterministic_id


def test_plan_id_is_deterministic_and_order_independent_for_sorted_identity_fields() -> None:
    first = deterministic_id(
        "plan", "series-a", "JPN", "2030-12-31", "point_in_time_reconstruction"
    )
    second = deterministic_id(
        "plan", "series-a", "JPN", "2030-12-31", "point_in_time_reconstruction"
    )
    assert first == second


def test_series_region_cutoff_and_mode_changes_produce_distinct_plan_ids() -> None:
    base = deterministic_id("plan", "series-a", "JPN", "2030-12-31", "point_in_time_reconstruction")
    assert base != deterministic_id(
        "plan", "series-b", "JPN", "2030-12-31", "point_in_time_reconstruction"
    )
    assert base != deterministic_id(
        "plan", "series-a", "WLD", "2030-12-31", "point_in_time_reconstruction"
    )
    assert base != deterministic_id(
        "plan", "series-a", "JPN", "2031-12-31", "point_in_time_reconstruction"
    )
    assert base != deterministic_id(
        "plan", "series-a", "JPN", "2030-12-31", "retrospective_revised"
    )


def test_approved_schedule_and_plan_states_are_explicit() -> None:
    assert len(CUTOFFS) == 39
    assert CUTOFFS[:10] == [f"{year}-12-31" for year in range(2010, 2020)]
    assert CUTOFFS[-11:] == [
        f"2026-{month:02d}-{day}"
        for month, day in [
            (1, "31"),
            (2, "28"),
            (3, "31"),
            (4, "30"),
            (5, "31"),
            (6, "30"),
            (7, "31"),
            (8, "31"),
            (9, "30"),
            (10, "31"),
            (11, "30"),
        ]
    ]
    assert "point_in_time_reconstruction" in MODES
    assert "retrospective_revised" in MODES
    assert {
        "source_unconfirmed",
        "applicability_unknown",
        "methodology_blocked",
        "not_applicable",
    }.issubset(PLAN_STATES)
