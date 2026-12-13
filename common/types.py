from dataclasses import dataclass, field
import math


@dataclass(frozen=True)
class Order:
    order_id: str
    user_id: str
    slot: int
    side: str
    region: str
    node: str
    energy_mwh: float
    limit_price: float
    arrival: int = 0

    def __post_init__(self):
        if self.side not in {'buy', 'sell'}:
            raise ValueError('side must be buy or sell')
        if not math.isfinite(self.energy_mwh) or self.energy_mwh <= 0:
            raise ValueError('energy_mwh must be positive and finite')
        if not math.isfinite(self.limit_price) or self.limit_price <= 0:
            raise ValueError('limit_price must be positive and finite')
        if self.slot < 0 or self.arrival < 0:
            raise ValueError('slot and arrival must be nonnegative')


@dataclass
class Trade:
    buyer: str
    seller: str
    buyer_order: str
    seller_order: str
    buyer_region: str
    seller_region: str
    delivered_mwh: float
    injected_mwh: float
    buyer_payment: float
    seller_receipt: float
    fee: float
    pool: str = ''


@dataclass
class MarketResult:
    method: str
    trades: list[Trade] = field(default_factory=list)
    diagnostics: dict = field(default_factory=dict)
    settlement: list[dict] = field(default_factory=list)
