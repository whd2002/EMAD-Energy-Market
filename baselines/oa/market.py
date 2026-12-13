from emad.config import EMADConfig
from .controller import AggregationPolicy, SinglePoolMarket


def clear(orders, grid, tariffs, liquidity_per_region=2000.0, fee_rate=0.003, config=None, aggregation=None, **options):
    if config is None:
        accepted = {name: value for name, value in options.items() if name in EMADConfig.__dataclass_fields__}
        config = EMADConfig(liquidity_per_region=liquidity_per_region, fee_rate=fee_rate, **accepted)
    elif isinstance(config, dict):
        config = EMADConfig(**config)
    policy = AggregationPolicy(**aggregation) if isinstance(aggregation, dict) else aggregation
    return SinglePoolMarket(orders, grid, tariffs, config, policy).run()
