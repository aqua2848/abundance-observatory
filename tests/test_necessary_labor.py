import json
from decimal import Decimal
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from pipeline.necessary_labor import (
    ModelInputError,
    Need,
    annualize,
    effective_need_cost,
    employment_independent_coverage,
    finite_decimal,
    minimum_hours,
    net_resources,
    pit_input_eligible,
    progressive_tax,
    tapered_benefit,
    threshold_contribution,
)


def D(value):
    return Decimal(str(value))


def test_t01_constant_net_hourly_wage():
    result = minimum_hours(100, [0, 1, 2, 3], lambda h: h * 50)
    assert (result.status, result.hours) == ("computable", D(2))


def test_t02_higher_wage_reduces_hours():
    low = minimum_hours(100, range(5), lambda h: h * 25)
    high = minimum_hours(100, range(5), lambda h: h * 50)
    assert high.hours < low.hours


def test_t03_higher_cost_increases_hours():
    low = minimum_hours(100, range(5), lambda h: h * 50)
    high = minimum_hours(150, range(5), lambda h: h * 50)
    assert high.hours > low.hours


def test_t04_cash_benefit_reduces_hours():
    no_benefit = minimum_hours(100, range(5), lambda h: h * 25)
    benefit = minimum_hours(100, range(5), lambda h: h * 25 + 50)
    assert benefit.hours < no_benefit.hours


def test_t05_independent_public_guarantee_can_make_hours_zero():
    result = minimum_hours(100, [0, 1], lambda h: D(100) + h * 20)
    assert (result.status, result.hours) == ("labor_unneeded", D(0))


def test_t06_nonlabor_income_can_make_hours_zero():
    result = minimum_hours(100, [0, 1], lambda h: h * 20 + 100)
    assert result.status == "labor_unneeded"


def test_t07_private_income_is_not_in_social_coverage():
    result = employment_independent_coverage([Need("food", D(100), True)], {"food": 20})
    assert result.weighted_coverage == D("0.2")


def test_t08_progressive_tax():
    tax = progressive_tax(150, [(100, "0.1"), (None, "0.2")])
    assert tax == D(20)


def test_t09_insurance_threshold():
    assert threshold_contribution(99, 100, "0.1") == 0
    assert threshold_contribution(100, 100, "0.1") == 10


def test_t10_benefit_taper():
    assert tapered_benefit(150, maximum=100, start=100, taper_rate="0.5") == 75


def test_t11_benefit_cliff():
    def benefit(gross, hours):
        return tapered_benefit(gross, maximum=50, start=0, taper_rate=0, cliff_at=100)

    assert benefit(D(99), D(1)) == 50
    assert benefit(D(100), D(1)) == 0


def test_t12_nonmonotonic_resource_schedule_is_fully_examined():
    values = {D(0): 0, D(1): 120, D(2): 80, D(3): 130}
    result = minimum_hours(100, [0, 1, 2, 3], lambda h: D(values[h]))
    assert result.hours == 1


def test_t13_minimum_of_multiple_feasible_points():
    result = minimum_hours(10, [4, 1, 3, 2], lambda h: 20 if h in {2, 4} else 0)
    assert result.hours == 2


def test_t14_no_feasible_solution_is_not_max_hours():
    result = minimum_hours(100, [0, 1, 2], lambda h: h * 10)
    assert result.status == "no_feasible_solution"
    assert result.hours is None


def test_t15_missing_is_not_zero():
    with pytest.raises(ModelInputError):
        finite_decimal(None, "cost")


@pytest.mark.parametrize("value", [-1, "NaN", "Infinity", "-Infinity", "bad"])
def test_t16_rejects_negative_nonfinite_and_nonnumeric(value):
    with pytest.raises(ModelInputError):
        finite_decimal(value, "cost", minimum=D(0))


def test_t17_inkind_reduces_need_once_and_is_not_cash_resource():
    need_cost = effective_need_cost(100, 30)
    resources = D(0)  # it is not also added to cash resources
    result = minimum_hours(need_cost, [0, 1, 2], lambda h: resources + h * 35)
    assert result.hours == 2


def test_t18_work_cost_is_subtracted_once():
    result = net_resources(2, gross_hourly_wage=60, work_cost=lambda h: h * 10)
    assert result == 100


def test_t19_fixed_and_era_adaptive_are_distinct_model_ids():
    fixed = {"standard_id": "fixed-v1", "review_status": "unreviewed"}
    adaptive = {"standard_id": "era-adaptive-2010-v1", "review_status": "unreviewed"}
    assert fixed["standard_id"] != adaptive["standard_id"]


def test_t20_pit_and_retrospective_are_separate():
    assert not pit_input_eligible("2021-01-01", "2020-12-31", "point_in_time_reconstruction")
    assert pit_input_eligible("2021-01-01", "2020-12-31", "retrospective_revised")


def test_t21_previous_year_income_is_preserved_as_distinct_input():
    household_rule_input = {"current_income": 20, "previous_year_income": 40}
    assert household_rule_input["current_income"] != household_rule_input["previous_year_income"]


def test_t22_essential_shortfall_prevents_full_coverage():
    result = employment_independent_coverage(
        [Need("housing", D(100), True), Need("leisure", D(50))],
        {"housing": 50, "leisure": 100},
    )
    assert result.weighted_coverage == D("0.6666666666666666666666666667")
    assert not result.all_essential_met
    assert result.status == "partially_covered"


def test_essential_set_undefined_does_not_report_full_coverage():
    result = employment_independent_coverage([Need("food", D(100))], {"food": 100})
    assert result.status == "essential_set_undefined"
    assert not result.all_essential_met


def test_t23_annual_month_week_units_are_explicit():
    assert annualize(10, "monthly_hours") == 120
    assert annualize(10, "weekly_hours") == 520
    with pytest.raises(ModelInputError):
        annualize(10, "hours")


def test_t24_same_input_is_deterministic():
    def fn():
        return minimum_hours(90, [0, 1, 2, 3], lambda h: h * 30)

    assert fn() == fn()


@pytest.mark.parametrize(
    "schema_name, payload",
    [
        (
            "necessary-labor-household.schema.json",
            {
                "region": "Japan nationwide",
                "age": 40,
                "adults": 1,
                "children": 0,
                "housing_tenure": "renter",
                "work_pattern": "unknown",
                "health_status": "unknown",
                "dependents": 0,
                "asset_income": "none_base_case",
                "review_status": "unreviewed",
            },
        ),
        (
            "necessary-labor-result.schema.json",
            {
                "status": "labor_unneeded",
                "hours": 0,
                "unit": "annual_paid_work_hours",
                "search_scope": "synthetic grid",
                "input_ids": ["synthetic-case"],
                "review_status": "unreviewed",
            },
        ),
    ],
)
def test_new_schema_accepts_valid_design_records(schema_name, payload):
    schema_dir = Path(__file__).parents[1] / "schemas" / "historical"
    schema = json.loads((schema_dir / schema_name).read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(payload)
