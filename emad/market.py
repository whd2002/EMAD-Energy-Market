from .config import EMADConfig
from .engine import EMADMarket


def clear(orders, grid, tariffs, liquidity_per_region=2000.0, fee_rate=0.003, config=None, **options):
    if config is None:
        accepted = {name: value for name, value in options.items() if name in EMADConfig.__dataclass_fields__}
        config = EMADConfig(liquidity_per_region=liquidity_per_region, fee_rate=fee_rate, **accepted)
    elif isinstance(config, dict):
        config = EMADConfig(**config)
    return EMADMarket(orders, grid, tariffs, config).run()
