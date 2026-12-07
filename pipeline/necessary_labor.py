"""Generic, synthetic-only helpers for basic-needs labor-hour models.

This module contains no Japanese tax, benefit, wage, or cost parameters. The
finite-grid solver reports a minimum only over the supplied feasible hours.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import isfinite


class ModelInputError(ValueError):
    """Raised when an input is missing, malformed, or outside its declared domain."""


@dataclass(frozen=True)
class Need:
    need_id: str
    cost: Decimal
    essential: bool = False


@dataclass(frozen=True)
class CoverageResult:
    status: str
    need_coverage: tuple[tuple[str, Decimal], ...]
    weighted_coverage: Decimal | None
    all_essential_met: bool
    review_status: str = "unreviewed"


@dataclass(frozen=True)
class HoursResult:
    status: str
    hours: Decimal | None
    resources: Decimal | None
    search_scope: str
    review_status: str = "unreviewed"


def finite_decimal(value: object, field: str, *, minimum: Decimal | None = None) -> Decimal:
    """Parse a finite numeric value; missing values are never interpreted as zero."""
    if value is None or isinstance(value, str) and not value.strip():
        raise ModelInputError(f"{field} is missing")
    if isinstance(value, bool):
        raise ModelInputError(f"{field} must be numeric, not boolean")
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ModelInputError(f"{field} must be numeric") from exc
    if not result.is_finite():
        raise ModelInputError(f"{field} must be finite")
    if minimum is not None and result < minimum:
        raise ModelInputError(f"{field} must be at least {minimum}")
    return result


def annualize(value: object, unit: str, field: str = "hours") -> Decimal:
    """Convert declared weekly/monthly/annual hours to annual hours."""
    amount = finite_decimal(value, field, minimum=Decimal(0))
    factors = {
        "annual_hours": Decimal(1),
        "monthly_hours": Decimal(12),
        "weekly_hours": Decimal("52"),
        "hours_per_year": Decimal(1),
    }
    if unit not in factors:
        raise ModelInputError(f"unsupported time unit: {unit}")
    return amount * factors[unit]


def progressive_tax(income: object, brackets: Iterable[tuple[object, object]]) -> Decimal:
    """Calculate synthetic marginal-bracket tax; brackets are (upper, rate), last upper=None."""
    amount = finite_decimal(income, "income", minimum=Decimal(0))
    parsed = [
        (
            None if upper is None else finite_decimal(upper, "upper", minimum=Decimal(0)),
            finite_decimal(rate, "rate", minimum=Decimal(0)),
        )
        for upper, rate in brackets
    ]
    if not parsed or parsed[-1][0] is not None:
        raise ModelInputError("tax brackets must end with an unbounded bracket")
    tax = Decimal(0)
    lower = Decimal(0)
    for upper, rate in parsed:
        if rate > 1:
            raise ModelInputError("tax rate must be in [0, 1]")
        taxable = (
            max(Decimal(0), amount - lower)
            if upper is None
            else max(Decimal(0), min(amount, upper) - lower)
        )
        tax += taxable * rate
        if upper is None or amount <= upper:
            break
        lower = upper
    return tax


def threshold_contribution(income: object, threshold: object, rate: object) -> Decimal:
    amount = finite_decimal(income, "income", minimum=Decimal(0))
    threshold_value = finite_decimal(threshold, "threshold", minimum=Decimal(0))
    rate_value = finite_decimal(rate, "rate", minimum=Decimal(0))
    if rate_value > 1:
        raise ModelInputError("contribution rate must be in [0, 1]")
    return amount * rate_value if amount >= threshold_value else Decimal(0)


def effective_need_cost(cost: object, in_kind_offset: object = 0) -> Decimal:
    """Apply a matched in-kind/public-price offset once on the needs side."""
    need = finite_decimal(cost, "need_cost", minimum=Decimal(0))
    offset = finite_decimal(in_kind_offset, "in_kind_offset", minimum=Decimal(0))
    return max(Decimal(0), need - offset)


def tapered_benefit(
    income: object,
    *,
    maximum: object,
    start: object,
    taper_rate: object,
    cliff_at: object | None = None,
) -> Decimal:
    amount = finite_decimal(income, "income", minimum=Decimal(0))
    cap = finite_decimal(maximum, "maximum", minimum=Decimal(0))
    start_value = finite_decimal(start, "start", minimum=Decimal(0))
    rate = finite_decimal(taper_rate, "taper_rate", minimum=Decimal(0))
    if rate > 1:
        raise ModelInputError("taper_rate must be in [0, 1]")
    if cliff_at is not None and amount >= finite_decimal(cliff_at, "cliff_at", minimum=Decimal(0)):
        return Decimal(0)
    return max(Decimal(0), cap - max(Decimal(0), amount - start_value) * rate)


def net_resources(
    hours: object,
    *,
    gross_hourly_wage: object,
    tax: Callable[[Decimal], Decimal] | None = None,
    contributions: Callable[[Decimal], Decimal] | None = None,
    cash_benefits: Callable[[Decimal, Decimal], Decimal] | None = None,
    nonlabor_income: object = 0,
    work_cost: Callable[[Decimal], Decimal] | None = None,
) -> Decimal:
    h = finite_decimal(hours, "hours", minimum=Decimal(0))
    wage = finite_decimal(gross_hourly_wage, "gross_hourly_wage", minimum=Decimal(0))
    gross = h * wage
    deductions = (tax(gross) if tax else Decimal(0)) + (
        contributions(gross) if contributions else Decimal(0)
    )
    benefit = cash_benefits(gross, h) if cash_benefits else Decimal(0)
    other = finite_decimal(nonlabor_income, "nonlabor_income", minimum=Decimal(0))
    costs = work_cost(h) if work_cost else Decimal(0)
    for label, value in (("tax", deductions), ("benefit", benefit), ("work_cost", costs)):
        finite_decimal(value, label)
    return gross - deductions + benefit + other - costs


def minimum_hours(
    cost: object, feasible_hours: Iterable[object], resources: Callable[[Decimal], Decimal]
) -> HoursResult:
    """Find the least feasible point on an explicit grid; supports nonmonotonic R(h)."""
    need = finite_decimal(cost, "cost", minimum=Decimal(0))
    points = sorted(
        {finite_decimal(h, "feasible_hours", minimum=Decimal(0)) for h in feasible_hours}
    )
    if not points:
        raise ModelInputError("feasible_hours must not be empty")
    evaluated = [(h, finite_decimal(resources(h), "resources")) for h in points]
    feasible = [(h, r) for h, r in evaluated if r >= need]
    if not feasible:
        return HoursResult(
            "no_feasible_solution", None, None, "minimum over supplied discrete feasible-hours grid"
        )
    h, value = feasible[0]
    return HoursResult(
        "labor_unneeded" if h == 0 else "computable",
        h,
        value,
        "minimum over supplied discrete feasible-hours grid",
    )


def employment_independent_coverage(
    needs: Iterable[Need], public_guarantees: dict[str, object]
) -> CoverageResult:
    """Per-need coverage by public employment-independent guarantees; private resources excluded."""
    need_list = list(needs)
    if not need_list:
        return CoverageResult("input_missing", (), None, False)
    if len({item.need_id for item in need_list}) != len(need_list):
        raise ModelInputError("need_id values must be unique")
    costs = [
        finite_decimal(item.cost, f"{item.need_id}.cost", minimum=Decimal(0)) for item in need_list
    ]
    if any(cost == 0 for cost in costs):
        raise ModelInputError("need cost must be positive for coverage calculation")
    ratios: list[tuple[str, Decimal]] = []
    for item, cost in zip(need_list, costs, strict=True):
        guarantee = finite_decimal(
            public_guarantees.get(item.need_id), f"guarantee.{item.need_id}", minimum=Decimal(0)
        )
        ratios.append((item.need_id, min(Decimal(1), guarantee / cost)))
    total_cost = sum(costs)
    weighted = (
        sum(cost * ratio for cost, (_, ratio) in zip(costs, ratios, strict=True)) / total_cost
    )
    essential_set_defined = any(item.essential for item in need_list)
    essential_met = essential_set_defined and all(
        ratio >= 1 for item, (_, ratio) in zip(need_list, ratios, strict=True) if item.essential
    )
    status = "essential_set_undefined"
    if essential_set_defined:
        status = "fully_covered" if essential_met and weighted == 1 else "partially_covered"
    return CoverageResult(
        status, tuple(ratios), weighted, essential_met
    )


def pit_input_eligible(publication_date: str | None, cutoff: str, mode: str) -> bool:
    """Minimal synthetic mode guard. Production callers must use repository temporal validator."""
    if mode == "point_in_time_reconstruction":
        if publication_date is None:
            return False
        return publication_date <= cutoff
    return mode in {"retrospective_revised", "retrospective_evaluation", "contemporaneous"}


def finite_float(value: float, field: str) -> float:
    """Small validator helper for callers that receive binary floats."""
    if not isfinite(value):
        raise ModelInputError(f"{field} must be finite")
    return value
