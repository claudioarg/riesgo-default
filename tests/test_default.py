from datetime import date

import numpy as np
import pytest

from riesgo import data
from riesgo.default import bond_inputs, cumulative_pd, implied_hazard, make_discount, pv, z_spread
from riesgo.schedules import BONDS, schedule

NO_RATES = make_discount([1.0, 30.0], [0.0, 0.0])
ZERO_BOND = ([(1.0, 100.0)], [(1.0, 100.0)])  # one payment of 100 in one year, 100 outstanding


def test_zero_bond_price_with_recovery_matches_closed_form():
    # 100*e^-0.1 + 0.4*100*(1 - e^-0.1) = 90.4837 + 3.8065
    flows, steps = ZERO_BOND
    assert pv(flows, steps, NO_RATES, 0.10, 0.4) == pytest.approx(94.2902, abs=1e-3)


def test_zero_recovery_hazard_is_hand_computed():
    # r = 4% flat, price 90, R = 0: h = ln(100 / (90 * 1.04)) = 0.06613
    flows, steps = ZERO_BOND
    flat = make_discount([1.0, 30.0], [0.04, 0.04])
    assert implied_hazard(flows, steps, flat, 90.0, 0.0) == pytest.approx(np.log(100 / (90 * 1.04)), abs=1e-9)


def test_hazard_round_trip_and_recovery_effect():
    flows, steps = bond_inputs("GD30", date(2026, 12, 7))
    curve = make_discount([1.0, 5.0, 30.0], [0.047, 0.0485, 0.0538])
    price = pv(flows, steps, curve, 0.08, 0.25)
    assert implied_hazard(flows, steps, curve, price, 0.25) == pytest.approx(0.08, abs=1e-9)
    # a higher assumed recovery needs a higher hazard to explain the same price
    assert implied_hazard(flows, steps, curve, price, 0.5) > implied_hazard(flows, steps, curve, price, 0.0)


def test_hazard_and_spread_relation():
    flows, steps = bond_inputs("GD35", date(2026, 12, 7))
    curve = make_discount([1.0, 30.0], [0.048, 0.048])
    s = z_spread(flows, curve, 70.0)
    # without recovery the two are the same thing in different compounding: h = ln(1 + s)
    assert implied_hazard(flows, steps, curve, 70.0, 0.0) == pytest.approx(np.log(1 + s), abs=1e-9)
    # with recovery h * (1 - R) is only a rough guide to s (the bond trades well below par)
    assert implied_hazard(flows, steps, curve, 70.0, 0.4) * 0.6 == pytest.approx(s, rel=0.25)


def test_price_is_risk_free_value_when_hazard_is_zero():
    flows, steps = bond_inputs("AL30", date(2026, 12, 7))
    curve = make_discount([1.0, 30.0], [0.05, 0.05])
    assert pv(flows, steps, curve, 0.0, 0.4) == pytest.approx(sum(cf / 1.05 ** t for t, cf in flows))


def test_no_solution_when_price_above_risk_free():
    flows, steps = ZERO_BOND
    assert implied_hazard(flows, steps, NO_RATES, 120.0, 0.4) is None


def test_cumulative_pd():
    assert cumulative_pd(0.1, 5) == pytest.approx(1 - np.exp(-0.5))


def test_treasury_interpolation_is_linear_between_tenors():
    curve = make_discount([1.0, 2.0], [0.04, 0.05])
    assert curve(1.5) == pytest.approx(1.045 ** -1.5)


def test_outstanding_principal_steps_down_with_amortisation():
    _, steps = bond_inputs("AL30", date(2026, 12, 7))
    assert steps[0][1] == pytest.approx(64.0)  # before the 2027-01-09 payment
    assert steps[-1][1] == pytest.approx(8.0)  # before the last payment


def test_copied_schedules_module_is_the_verified_one():
    assert sum(f.principal for f in schedule("GD41")) == pytest.approx(100.0)
    assert schedule("GD30") == schedule("AL30")
    assert len(BONDS) == 11


def test_treasury_loader_reads_exact_day(tmp_path):
    path = tmp_path / "t.csv"
    path.write_text('Date,"1 Mo","1 Yr","10 Yr"\n12/07/2026,4.28,4.68,5.01\n12/04/2026,4.28,4.67,5.01\n')
    tenors, yields = data.load_treasury(path, date(2026, 12, 7))
    assert list(yields) == pytest.approx([0.0428, 0.0468, 0.0501])
    assert list(tenors) == pytest.approx([1 / 12, 1, 10])
