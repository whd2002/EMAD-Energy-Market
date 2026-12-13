from dataclasses import dataclass
from math import sqrt, isfinite


@dataclass(frozen=True)
class SwapQuote:
    energy: float
    money: float
    fee: float


class ConcentratedPool:
    """Real/virtual reserves from Eqs. (9)-(16), with M-token fees in reserves."""

    def __init__(self, lower, upper, real_energy, fee_rate=0.003):
        if not all(isfinite(value) for value in (lower, upper, real_energy, fee_rate)):
            raise ValueError('Pool parameters must be finite')
        if not 0 < lower < upper or real_energy <= 0 or not 0 <= fee_rate < 1:
            raise ValueError('Invalid tariff interval, liquidity, or fee')
        self.lower, self.upper, self.fee_rate = lower, upper, fee_rate
        self.equilibrium = 4 * lower * upper / (sqrt(lower) + sqrt(upper)) ** 2
        self.liquidity = real_energy / (1 / sqrt(self.equilibrium) - 1 / sqrt(upper))
        self.virtual_energy = self.liquidity / sqrt(upper)
        self.virtual_money = self.liquidity * sqrt(lower)
        self.energy = real_energy
        self.money = self.liquidity * (sqrt(self.equilibrium) - sqrt(lower))
        self.initial_energy, self.initial_money = self.energy, self.money
        self.fees = 0.0
        self.closed = False
        self.trading_started = False

    @property
    def price(self):
        return (self.money + self.virtual_money) / (self.energy + self.virtual_energy)

    @property
    def invariant(self):
        return (self.money + self.virtual_money) * (self.energy + self.virtual_energy)

    def add_liquidity(self, real_energy):
        if self.closed or self.trading_started or not isfinite(real_energy) or abs(self.price - self.equilibrium) > 1e-8 or real_energy <= 0:
            raise ValueError('Liquidity additions require initialization at equilibrium')
        share = real_energy / self.energy
        added_money = self.money * share
        self.energy += real_energy
        self.money += added_money
        self.virtual_energy *= 1 + share
        self.virtual_money *= 1 + share
        self.liquidity *= 1 + share
        self.initial_energy, self.initial_money = self.energy, self.money
        return added_money

    def quote_buy(self, energy):
        if self.closed or not isfinite(energy) or energy <= 0 or energy > self.energy + 1e-9:
            raise ValueError('Insufficient real energy or invalid buy quantity')
        total_energy = self.energy + self.virtual_energy
        money = self.invariant / (total_energy - energy) - (self.money + self.virtual_money)
        fee = money * self.fee_rate
        price_after = (self.money + money + fee + self.virtual_money) / (total_energy - energy)
        if price_after > self.upper + 1e-9:
            raise ValueError('Buy would exceed upper tariff')
        return SwapQuote(energy, money, fee)

    def quote_sell(self, energy):
        if self.closed or not isfinite(energy) or energy <= 0:
            raise ValueError('Invalid sell quantity')
        total_energy = self.energy + self.virtual_energy
        money = self.money + self.virtual_money - self.invariant / (total_energy + energy)
        fee = money * self.fee_rate
        after_money = self.money - money + fee
        price_after = (after_money + self.virtual_money) / (total_energy + energy)
        if after_money < -1e-9 or price_after < self.lower - 1e-9:
            raise ValueError('Sell would deplete money or cross lower tariff')
        return SwapQuote(energy, money, fee)

    def buy(self, energy):
        quote = self.quote_buy(energy)
        self.trading_started = True
        self.energy -= energy
        self.money += quote.money + quote.fee
        self.fees += quote.fee
        return quote

    def sell(self, energy):
        quote = self.quote_sell(energy)
        self.trading_started = True
        self.energy += energy
        self.money -= quote.money - quote.fee
        self.fees += quote.fee
        return quote

    def finalize(self, seller_deposits, lp_shares=None):
        if self.closed:
            raise ValueError('Pool already finalized')
        shares = lp_shares or {'aggregate_lp': 1.0}
        if any(value < 0 for value in shares.values()) or abs(sum(shares.values()) - 1) > 1e-9:
            raise ValueError('LP shares must be nonnegative and sum to one')
        refunds = []
        energy, money, fees = self.energy, self.money, self.fees
        for deposit in seller_deposits:
            unsold = deposit['remaining']
            if not all(isfinite(deposit[key]) for key in ['remaining', 'energy', 'money', 'fee']):
                raise ValueError('Commitment balances must be finite')
            if deposit['energy'] <= 0 or unsold < -1e-8 or unsold > deposit['energy'] + 1e-8:
                raise ValueError('Invalid unsold commitment quantity')
            fraction = unsold / deposit['energy']
            money_return = deposit['money'] * fraction
            fee_return = deposit['fee'] * fraction
            energy -= unsold
            money += money_return - fee_return
            fees -= fee_return
            refunds.append({'seller': deposit['seller'], 'energy_return': unsold,
                            'money_return': money_return, 'fee_return': fee_return})
        if energy < -1e-7 or money < -1e-7:
            raise RuntimeError('Finalization would produce negative real reserves')
        distribution = {name: {'energy_mwh': max(0.0, energy) * share,
                               'money': max(0.0, money) * share,
                               'fee_income_included': max(0.0, fees) * share} for name, share in shares.items()}
        self.energy, self.money, self.fees, self.closed = 0.0, 0.0, 0.0, True
        return {'seller_refunds': refunds, 'lp_distribution': distribution}
