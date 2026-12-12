"""ZRI core: deterministic revenue calculations.

All financial maths for the zlr-revenue-manager skill lives here so that no
figure in a report depends on language-model arithmetic. Money uses Decimal,
rounded to cents (ROUND_HALF_UP). Every function is pure: no network, no I/O.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

CENT = Decimal("0.01")


def D(x) -> Decimal:
    """Coerce to Decimal without float artefacts."""
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x))


def num_or_none(x) -> Decimal | None:
    """Decimal for numeric input; None for blanks and API sentinels like 'Unavailable'."""
    if x is None or isinstance(x, bool):
        return None
    try:
        return Decimal(str(x).strip().rstrip("%").strip())
    except Exception:
        return None


def money(x) -> Decimal:
    return D(x).quantize(CENT, rounding=ROUND_HALF_UP)


def pct(numerator, denominator) -> Decimal | None:
    """Ratio as a Decimal in [0, 1+]; None when the denominator is zero."""
    den = D(denominator)
    if den == 0:
        return None
    return (D(numerator) / den).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


# --------------------------------------------------------------------------
# Core KPIs
# --------------------------------------------------------------------------

def occupancy(nights_booked: int, nights_available: int) -> Decimal | None:
    """Booked / available. Owner blocks must already be excluded from available."""
    if nights_booked < 0 or nights_available < 0:
        raise ValueError("nights cannot be negative")
    if nights_booked > nights_available:
        raise ValueError("booked nights exceed available nights: check owner blocks")
    return pct(nights_booked, nights_available)


def adr(accommodation_revenue, nights_booked: int) -> Decimal | None:
    if nights_booked == 0:
        return None
    return money(D(accommodation_revenue) / nights_booked)


def revpar(accommodation_revenue, nights_available: int) -> Decimal | None:
    if nights_available == 0:
        return None
    return money(D(accommodation_revenue) / nights_available)


# --------------------------------------------------------------------------
# Stay economics
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class StayTerms:
    """Verified commercial inputs for one stay option.

    Every rate is a fraction (0.15 = 15 %). Nothing has a default value that
    could be mistaken for a verified ZLR term: callers must pass them.
    """
    nightly_rate: Decimal
    nights: int
    channel_commission: Decimal          # OTA host fee on accommodation
    payment_processing: Decimal          # Stripe etc. on guest total (0 if OTA collects)
    management_fee: Decimal              # ZLR share of net accommodation (managed); 0 for leased
    cleaning_fee_charged: Decimal        # charged to guest per stay
    cleaning_cost: Decimal               # cost of one turnover
    mid_stay_cleans: int = 0             # extra cleans during long stays
    variable_cost_per_night: Decimal = Decimal("0")  # linen, consumables, utilities uplift
    model: str = "managed"               # managed | leased | partner

    def __post_init__(self):
        if self.nights <= 0:
            raise ValueError("nights must be positive")
        for name in ("channel_commission", "payment_processing", "management_fee"):
            v = D(getattr(self, name))
            if v < 0 or v >= 1:
                raise ValueError(f"{name} must be a fraction in [0, 1)")
        if self.model not in {"managed", "leased", "partner"}:
            raise ValueError("model must be managed, leased or partner")


@dataclass
class StayResult:
    gross_accommodation: Decimal
    guest_total: Decimal
    commission: Decimal
    processing: Decimal
    net_accommodation: Decimal
    cleaning_margin: Decimal
    variable_costs: Decimal
    owner_net: Decimal
    zlr_contribution: Decimal
    per_night_owner: Decimal
    per_night_zlr: Decimal
    notes: list[str] = field(default_factory=list)


def stay_economics(t: StayTerms) -> StayResult:
    """Split one stay into owner return and ZLR contribution.

    managed: owner keeps net accommodation less management fee and variable
             costs; ZLR keeps the management fee plus cleaning margin.
    leased:  ZLR keeps everything (rent to the landlord is a fixed cost and is
             handled outside this per-stay view); owner_net is reported as 0.
    partner: treated like managed but flagged for the partner split to be applied.
    """
    rate = D(t.nightly_rate)
    gross = money(rate * t.nights)
    clean_fee = money(t.cleaning_fee_charged)
    guest_total = gross + clean_fee
    commission = money(gross * D(t.channel_commission))
    processing = money(guest_total * D(t.payment_processing))
    net_acc = gross - commission - processing
    cleans = 1 + t.mid_stay_cleans
    cleaning_margin = clean_fee - money(D(t.cleaning_cost) * cleans)
    variable = money(D(t.variable_cost_per_night) * t.nights)
    notes: list[str] = []
    if cleaning_margin < 0:
        notes.append(f"cleaning shortfall {cleaning_margin}")

    if t.model == "leased":
        owner = Decimal("0.00")
        zlr = net_acc + cleaning_margin - variable
    else:
        fee = money(net_acc * D(t.management_fee))
        owner = net_acc - fee - variable
        zlr = fee + cleaning_margin
        if t.model == "partner":
            notes.append("partner split not applied: confirm agreement")
    return StayResult(
        gross_accommodation=gross,
        guest_total=guest_total,
        commission=commission,
        processing=processing,
        net_accommodation=net_acc,
        cleaning_margin=cleaning_margin,
        variable_costs=variable,
        owner_net=owner,
        zlr_contribution=zlr,
        per_night_owner=money(owner / t.nights),
        per_night_zlr=money(zlr / t.nights),
        notes=notes,
    )


def break_even_rate(target_owner_net, t: StayTerms) -> Decimal:
    """Nightly rate at which a stay gives the owner `target_owner_net` in total.

    Solved in closed form from stay_economics (managed/partner models only).
    """
    if t.model == "leased":
        raise ValueError("break-even for leased stock uses rent, not owner net")
    n = t.nights
    c, p, m = D(t.channel_commission), D(t.payment_processing), D(t.management_fee)
    clean = D(t.cleaning_fee_charged)
    var = D(t.variable_cost_per_night) * n
    # owner = (1-m) * (R*n*(1-c) - p*(R*n + clean)) - var
    k = (1 - m) * n * (1 - c - p)
    const = -(1 - m) * p * clean - var
    if k <= 0:
        raise ValueError("fees consume the whole rate")
    return money((D(target_owner_net) - const) / k)


# --------------------------------------------------------------------------
# Calendar helpers
# --------------------------------------------------------------------------

def daterange(start: date, end_exclusive: date) -> Iterable[date]:
    d = start
    while d < end_exclusive:
        yield d
        d += timedelta(days=1)


def lead_time_bucket(days: int) -> str:
    """ZRI forward-looking windows (Phase 4)."""
    if days < 0:
        raise ValueError("lead time cannot be negative")
    for upper, label in ((3, "0-3"), (7, "4-7"), (14, "8-14"), (30, "15-30"),
                         (60, "31-60"), (90, "61-90"), (180, "91-180"), (365, "181-365")):
        if days <= upper:
            return label
    return "365+"


# --------------------------------------------------------------------------
# Wet-season floor: long-term-rent equivalent (Benji's method, 12 Dec 2026)
# --------------------------------------------------------------------------

def rent_equivalent_floor(weekly_rent, guests: int, electricity_pp_week,
                          internet_per_month=Decimal("100")) -> Decimal:
    """Nightly floor = (comparable furnished weekly rent
                        + electricity per person per week x guests
                        + internet per month as a weekly amount) / 7.

    weekly_rent: furnished long-term rent for a comparable property (same street
    or area, same bed/bath, similar size). Internet converts monthly to weekly as
    x12/52. This is the owner's long-let alternative, before any channel or
    management fees.
    """
    if guests <= 0:
        raise ValueError("guests must be positive")
    internet_week = D(internet_per_month) * 12 / 52
    weekly = D(weekly_rent) + D(electricity_pp_week) * guests + internet_week
    return money(weekly / 7)


def gross_up_for_fees(net_nightly, channel_commission, management_fee) -> Decimal:
    """Published price needed so the owner still nets `net_nightly`
    after channel commission and management fee."""
    keep = (1 - D(channel_commission)) * (1 - D(management_fee))
    if keep <= 0:
        raise ValueError("fees consume the whole rate")
    return money(D(net_nightly) / keep)
