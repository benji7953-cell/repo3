from decimal import Decimal

import pytest

from zri_core import (StayTerms, adr, break_even_rate, lead_time_bucket, money,
                      occupancy, revpar, stay_economics)


def terms(**kw):
    base = dict(nightly_rate=Decimal("300"), nights=10, channel_commission=Decimal("0.15"),
                payment_processing=Decimal("0"), management_fee=Decimal("0.20"),
                cleaning_fee_charged=Decimal("250"), cleaning_cost=Decimal("200"))
    base.update(kw)
    return StayTerms(**base)


def test_kpis():
    assert occupancy(15, 30) == Decimal("0.5000")
    assert occupancy(0, 0) is None
    assert adr(4500, 15) == Decimal("300.00")
    assert revpar(4500, 30) == Decimal("150.00")
    assert adr(100, 0) is None


def test_occupancy_rejects_blocks_counted_as_vacancy():
    with pytest.raises(ValueError):
        occupancy(31, 30)


def test_money_rounds_half_up():
    assert money("0.005") == Decimal("0.01")
    assert money(0.1 + 0.2) == Decimal("0.30")


def test_managed_stay_split():
    r = stay_economics(terms())
    assert r.gross_accommodation == Decimal("3000.00")
    assert r.commission == Decimal("450.00")
    assert r.net_accommodation == Decimal("2550.00")
    assert r.zlr_contribution == Decimal("560.00")      # 510 fee + 50 cleaning margin
    assert r.owner_net == Decimal("2040.00")
    # conservation: owner + zlr + commission + processing + cleaning cost = guest total
    assert r.owner_net + r.zlr_contribution + r.commission + r.processing + Decimal("200") == r.guest_total


def test_cleaning_shortfall_flagged():
    r = stay_economics(terms(cleaning_fee_charged=Decimal("150")))
    assert r.cleaning_margin == Decimal("-50.00")
    assert any("cleaning shortfall" in n for n in r.notes)


def test_mid_stay_cleans_reduce_margin():
    r = stay_economics(terms(nights=30, mid_stay_cleans=2))
    assert r.cleaning_margin == Decimal("250") - Decimal("600")


def test_leased_model_has_no_owner_share():
    r = stay_economics(terms(model="leased", management_fee=Decimal("0")))
    assert r.owner_net == 0
    assert r.zlr_contribution == Decimal("2600.00")


def test_partner_model_flagged():
    assert any("partner" in n for n in stay_economics(terms(model="partner")).notes)


def test_invalid_terms_rejected():
    with pytest.raises(ValueError):
        terms(channel_commission=Decimal("1.2"))
    with pytest.raises(ValueError):
        terms(nights=0)
    with pytest.raises(ValueError):
        terms(model="sublet")


def test_break_even_round_trips():
    t = terms(payment_processing=Decimal("0.0175"), variable_cost_per_night=Decimal("12"))
    rate = break_even_rate(Decimal("2040"), t)
    r = stay_economics(StayTerms(**{**t.__dict__, "nightly_rate": rate}))
    assert abs(r.owner_net - Decimal("2040")) <= Decimal("0.10")


@pytest.mark.parametrize("days,label", [(0, "0-3"), (3, "0-3"), (4, "4-7"), (14, "8-14"),
                                        (30, "15-30"), (61, "61-90"), (365, "181-365"), (400, "365+")])
def test_lead_time_buckets(days, label):
    assert lead_time_bucket(days) == label


def test_rent_equivalent_floor_kayak_example():
    from zri_core import rent_equivalent_floor
    # $1,400/wk + 4 guests x $25 + $100/mo internet = 1523.08/wk -> 217.58/night
    assert rent_equivalent_floor(1400, 4, 25) == Decimal("217.58")
    assert rent_equivalent_floor(1400, 6, 30) == Decimal("229.01")
    with pytest.raises(ValueError):
        rent_equivalent_floor(1400, 0, 25)


def test_gross_up_for_fees():
    from zri_core import gross_up_for_fees
    assert gross_up_for_fees(100, Decimal("0.15"), Decimal("0.20")) == Decimal("147.06")
    assert gross_up_for_fees(100, 0, 0) == Decimal("100.00")
