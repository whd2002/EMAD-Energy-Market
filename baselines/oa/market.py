from emad.market import clear as clear_amm


def clear(orders, grid, tariffs, **options):
    return clear_amm(orders, grid, tariffs, pooled=True, method='OA', **options)
