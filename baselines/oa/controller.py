"""Single-pool market policy with explicit tariff and LP aggregation rules."""

from dataclasses import dataclass
from emad.config import LiquidityProvider
from emad.engine import EMADMarket


@dataclass(frozen=True)
class AggregationPolicy:
    tariff_rule: str = 'intersection'
    liquidity_rule: str = 'equal_total_energy'
    common_lower: float | None = None
    common_upper: float | None = None

    def bounds(self, tariffs):
        if self.tariff_rule == 'intersection':
            lower = max(bounds[0] for bounds in tariffs.values())
            upper = min(bounds[1] for bounds in tariffs.values())
        elif self.tariff_rule == 'explicit':
            lower, upper = self.common_lower, self.common_upper
            if lower is None or upper is None:
                raise ValueError('Explicit global tariff bounds are required')
        else:
            raise ValueError('Unknown global tariff aggregation rule')
        if not 0 < lower < upper:
            raise ValueError('Regional tariffs have no admissible common AMM interval')
        return lower, upper


class SinglePoolMarket(EMADMarket):
    method = 'OA'

    def __init__(self, orders, grid, tariffs, config=None, policy=None):
        super().__init__(orders, grid, tariffs, config)
        self.policy = policy or AggregationPolicy()

    def pool_for_region(self, region):
        return 'global'

    def pool_definitions(self):
        bounds = self.policy.bounds(self.tariffs)
        if self.policy.liquidity_rule != 'equal_total_energy':
            raise ValueError('Unsupported liquidity rule; money equality is not implied')
        positions = self.config.lp_positions
        if positions:
            positions = [LiquidityProvider(**item) if isinstance(item, dict) else item for item in positions]
        else:
            positions = [LiquidityProvider('aggregate-' + region, region,
                         self.config.liquidity_per_region) for region in self.tariffs]
        if any(position.region not in self.tariffs for position in positions):
            raise ValueError('Unknown LP region')
        return {'global': (bounds, positions)}

    def finalize(self):
        result = super().finalize()
        result.diagnostics['aggregation_policy'] = {
            'pool_count': 1, 'tariff_rule': self.policy.tariff_rule,
            'liquidity_rule': self.policy.liquidity_rule,
            'seller_nodes_preserved': True, 'local_participant_price_limits': True,
            'equal_money_liquidity_claimed': False}
        return result
