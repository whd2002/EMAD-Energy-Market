import pytest
from emad.pool import ConcentratedPool


def test_equilibrium_and_virtual_reserves():
    pool = ConcentratedPool(30, 100, 2000)
    assert pool.price == pytest.approx(pool.equilibrium)
    assert pool.invariant == pytest.approx(pool.liquidity ** 2)
    assert pool.virtual_energy > pool.energy
    money = pool.add_liquidity(1000)
    assert money > 0
    assert pool.price == pytest.approx(pool.equilibrium)


def test_fee_free_product_and_roundtrip():
    pool = ConcentratedPool(30, 100, 2000, fee_rate=0)
    initial = (pool.energy, pool.money, pool.invariant)
    bought = pool.buy(100)
    assert pool.invariant == pytest.approx(initial[2])
    sold = pool.sell(100)
    assert sold.money == pytest.approx(bought.money)
    assert pool.energy == pytest.approx(initial[0])
    assert pool.money == pytest.approx(initial[1])


def test_rejection_is_atomic():
    pool = ConcentratedPool(30, 100, 2000)
    initial = (pool.energy, pool.money, pool.fees)
    with pytest.raises(ValueError):
        pool.buy(2001)
    with pytest.raises(ValueError):
        pool.sell(1e9)
    assert (pool.energy, pool.money, pool.fees) == initial


def test_fees_grow_product_and_settlement_conserves_money():
    pool = ConcentratedPool(30, 100, 2000)
    initial_energy, initial_money = pool.energy, pool.money
    original_product = pool.invariant
    sold = pool.sell(100)
    assert pool.invariant > original_product
    bought = pool.buy(40)
    settlement = pool.finalize([{'seller': 'seller', 'energy': 100, 'remaining': 60,
                                'money': sold.money, 'fee': sold.fee}], {'alice': 0.4, 'bob': 0.6})
    seller_keeps = (sold.money - sold.fee) * 0.4
    lp_money = sum(value['money'] for value in settlement['lp_distribution'].values())
    lp_energy = sum(value['energy_mwh'] for value in settlement['lp_distribution'].values())
    assert lp_money + seller_keeps == pytest.approx(initial_money + bought.money + bought.fee)
    assert lp_energy == pytest.approx(initial_energy)
    assert pool.energy == pool.money == 0
    with pytest.raises(ValueError):
        pool.finalize([])


@pytest.mark.parametrize('lower,upper,energy,fee', [(0,100,1,0), (100,30,1,0), (30,100,-1,0), (30,100,1,1)])
def test_invalid_parameters(lower, upper, energy, fee):
    with pytest.raises(ValueError):
        ConcentratedPool(lower, upper, energy, fee)
