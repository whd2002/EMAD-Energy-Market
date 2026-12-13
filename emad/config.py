from dataclasses import dataclass, field


@dataclass(frozen=True)
class LiquidityProvider:
    user_id: str
    region: str
    energy_mwh: float


@dataclass
class EMADConfig:
    fee_rate: float = 0.003
    liquidity_per_region: float = 2000.0
    routing: str = 'enumeration'
    dual_iterations: int = 100
    dual_step: float = 1.0
    retry_buyers: bool = False
    settle_with_grid: bool = True
    auto_fund_accounts: bool = True
    lp_positions: list[LiquidityProvider] = field(default_factory=list)
    initial_balances: dict = field(default_factory=dict)
    include_ledger: bool = True

    def __post_init__(self):
        self.lp_positions = [LiquidityProvider(**position) if isinstance(position, dict) else position
                             for position in self.lp_positions]
        if not 0 <= self.fee_rate < 1 or self.liquidity_per_region <= 0:
            raise ValueError('Invalid fee or liquidity configuration')
        if self.routing not in {'enumeration', 'dual'}:
            raise ValueError('Unknown EMAD routing method')
        if self.dual_iterations < 1 or self.dual_step <= 0:
            raise ValueError('Invalid dual-solver settings')
