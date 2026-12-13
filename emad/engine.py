"""Slot lifecycle with explicit wallets, commitments, routing, and settlement."""

from contextlib import contextmanager
from copy import deepcopy
from time import perf_counter
from common.ledger import Ledger
from common.types import MarketResult, Trade
from .config import EMADConfig, LiquidityProvider
from .pool import ConcentratedPool
from .routing import SellerRouter


class EMADMarket:
    method = 'EMAD'

    def __init__(self, orders, grid, tariffs, config=None):
        self.orders = sorted(list(orders), key=lambda order: (order.arrival, order.order_id))
        self.grid = grid
        self.tariffs = tariffs
        self.config = config or EMADConfig()
        self.ledger = Ledger()
        self.result = MarketResult(self.method)
        self.pools = {}
        self.commitments = {}
        self.lp_shares = {}
        self.phase = 'created'
        self.remaining = {order.order_id: order.energy_mwh for order in self.orders}
        self.states = {order.order_id: 'submitted' for order in self.orders}
        self.waiting = []
        self.routing_records = []
        self.matching_times = []
        self.router = SellerRouter(self.config.routing, self.config.dual_iterations, self.config.dual_step)
        if len(self.remaining) != len(self.orders):
            raise ValueError('Order IDs must be unique')
        if len({order.slot for order in self.orders}) > 1:
            raise ValueError('A market instance clears exactly one slot')
        for order in self.orders:
            if order.region not in tariffs or order.node not in grid.index:
                raise ValueError('Order refers to an unknown region or network node')

    @staticmethod
    def wallet(user_id):
        return 'user:' + user_id

    @staticmethod
    def pool_wallet(pool_id):
        return 'pool:' + pool_id

    def pool_for_region(self, region):
        return region

    def pool_definitions(self):
        positions = self.config.lp_positions
        if positions:
            positions = [LiquidityProvider(**entry) if isinstance(entry, dict) else entry for entry in positions]
        else:
            positions = [LiquidityProvider('aggregate', region, self.config.liquidity_per_region)
                         for region in self.tariffs]
        definitions = {}
        for region, bounds in self.tariffs.items():
            selected = [position for position in positions if position.region == region]
            if not selected:
                raise ValueError(f'Missing LP positions in {region}')
            definitions[region] = (tuple(bounds), selected)
        if any(position.region not in self.tariffs for position in positions):
            raise ValueError('LP position refers to an unknown region')
        return definitions

    def open_funded(self, account, energy, money):
        supplied = self.config.initial_balances.get(account)
        if supplied is not None:
            self.ledger.open(account, supplied.get('energy', 0), supplied.get('money', 0))
        elif self.config.auto_fund_accounts:
            self.ledger.open(account, energy, money)
        else:
            raise ValueError(f'Explicit opening balance required for {account}')

    def initialize(self):
        if self.phase != 'created':
            raise RuntimeError('Initialization is only permitted once')
        user_funding = {}
        for order in self.orders:
            funds = user_funding.setdefault(order.user_id, {'energy': 0.0, 'money': 0.0})
            if order.side == 'sell':
                funds['energy'] += order.energy_mwh
            else:
                funds['money'] += order.energy_mwh * max(order.limit_price, self.tariffs[order.region][1])
        for user_id, balances in user_funding.items():
            self.open_funded(self.wallet(user_id), **balances)
        self.ledger.open('loss_account')
        grid_energy = sum(order.energy_mwh for order in self.orders if order.side == 'buy')
        grid_money = sum(order.energy_mwh * self.tariffs[order.region][0]
                         for order in self.orders if order.side == 'sell')
        self.ledger.open('external_grid', grid_energy, grid_money)
        for pool_id, (bounds, positions) in self.pool_definitions().items():
            if any(position.energy_mwh <= 0 for position in positions):
                raise ValueError('LP energy contributions must be positive')
            energy = sum(position.energy_mwh for position in positions)
            pool = ConcentratedPool(*bounds, energy, self.config.fee_rate)
            self.pools[pool_id] = pool
            self.ledger.open(self.pool_wallet(pool_id))
            shares = {}
            for ordinal, position in enumerate(positions):
                account = f'lp:{pool_id}:{position.user_id}:{ordinal}'
                share = position.energy_mwh / energy
                money = pool.initial_money * share
                self.open_funded(account, position.energy_mwh, money)
                self.ledger.transfer(account, self.pool_wallet(pool_id), 'energy', position.energy_mwh, 'lp_deposit')
                self.ledger.transfer(account, self.pool_wallet(pool_id), 'money', money, 'lp_deposit')
                shares[account] = share
            self.lp_shares[pool_id] = shares
        self.phase = 'trading'
        self.ledger.record('initialization_completed', pools=list(self.pools))

    @contextmanager
    def atomic(self):
        snapshot = (deepcopy(self.pools), deepcopy(self.commitments), deepcopy(self.grid.__dict__),
                    deepcopy(self.remaining), deepcopy(self.states), deepcopy(self.result))
        with self.ledger.transaction():
            try:
                yield
            except Exception:
                self.pools, self.commitments, grid_state, self.remaining, self.states, self.result = snapshot
                self.grid.__dict__.clear()
                self.grid.__dict__.update(grid_state)
                raise

    def submit_sell(self, order):
        pool_id = self.pool_for_region(order.region)
        pool = self.pools[pool_id]
        quote = pool.quote_sell(order.energy_mwh)
        minimum = max(order.limit_price, self.tariffs[order.region][0]) * order.energy_mwh
        if quote.money - quote.fee < minimum - 1e-8:
            raise ValueError('seller_reservation_price')
        with self.atomic():
            escrow = 'escrow:' + order.order_id
            self.ledger.open(escrow)
            self.ledger.transfer(self.wallet(order.user_id), self.pool_wallet(pool_id), 'energy',
                                 order.energy_mwh, order.order_id)
            pool.sell(order.energy_mwh)
            self.ledger.transfer(self.pool_wallet(pool_id), escrow, 'money',
                                 quote.money - quote.fee, order.order_id)
            self.commitments[order.order_id] = {
                'seller': order.user_id, 'order': order, 'pool_id': pool_id, 'escrow': escrow,
                'energy': order.energy_mwh, 'remaining': order.energy_mwh,
                'money': quote.money, 'fee': quote.fee}
            self.states[order.order_id] = 'committed'
            self.ledger.record('sell_committed', order_id=order.order_id, pool=pool_id, price=pool.price)

    def execute_buy(self, order):
        started = perf_counter()
        budget = self.ledger.balance(self.wallet(order.user_id)).money
        candidates, rejected = self.router.candidates(order, self.pools, self.commitments,
                                                       self.grid, self.tariffs, budget)
        selected, information = self.router.select(candidates)
        self.matching_times.append({'order_id': order.order_id, 'seconds': perf_counter() - started})
        self.routing_records.append({'order_id': order.order_id, 'rejected_candidates': rejected, **information})
        if selected is None:
            return False
        with self.atomic():
            commitment = self.commitments[selected.commitment_id]
            seller = commitment['order']
            pool = self.pools[selected.pool_id]
            quote = selected.quote
            swap = pool.buy(quote.injected_mwh)
            payment = swap.money + swap.fee
            receipt = (commitment['money'] - commitment['fee']) * quote.injected_mwh / commitment['energy']
            seller_fee = commitment['fee'] * quote.injected_mwh / commitment['energy']
            self.ledger.transfer(self.wallet(order.user_id), self.pool_wallet(selected.pool_id),
                                 'money', payment, order.order_id)
            self.ledger.transfer(self.pool_wallet(selected.pool_id), self.wallet(order.user_id),
                                 'energy', order.energy_mwh, order.order_id)
            self.ledger.transfer(self.pool_wallet(selected.pool_id), 'loss_account',
                                 'energy', quote.injected_mwh - order.energy_mwh, order.order_id)
            self.ledger.transfer(commitment['escrow'], self.wallet(seller.user_id),
                                 'money', receipt, order.order_id)
            self.grid.commit(quote, seller.node, order.node)
            commitment['remaining'] -= quote.injected_mwh
            self.remaining[seller.order_id] -= quote.injected_mwh
            self.remaining[order.order_id] = 0.0
            self.states[order.order_id] = 'filled'
            self.states[seller.order_id] = 'filled' if commitment['remaining'] < 1e-8 else 'partially_filled'
            self.result.trades.append(Trade(order.user_id, seller.user_id, order.order_id, seller.order_id,
                order.region, seller.region, order.energy_mwh, quote.injected_mwh,
                payment, receipt, swap.fee + seller_fee, selected.pool_id))
            self.ledger.record('buy_executed', order_id=order.order_id, seller_order=seller.order_id,
                               pool=selected.pool_id, price=pool.price,
                               delivered=order.energy_mwh, loss=quote.injected_mwh - order.energy_mwh)
        return True

    def process_orders(self):
        if self.phase != 'trading':
            raise RuntimeError('The transaction window is not open')
        for order in self.orders:
            try:
                if order.side == 'sell':
                    self.submit_sell(order)
                    if self.config.retry_buyers:
                        pending, self.waiting = self.waiting, []
                        for buyer in pending:
                            try:
                                if not self.execute_buy(buyer):
                                    self.waiting.append(buyer)
                            except (ValueError, RuntimeError) as error:
                                self.states[buyer.order_id] = 'rejected'
                                self.ledger.record('order_rejected', order_id=buyer.order_id,
                                                   reason=str(error))
                elif not self.execute_buy(order):
                    self.states[order.order_id] = 'unmatched'
                    if self.config.retry_buyers:
                        self.waiting.append(order)
            except (ValueError, RuntimeError) as error:
                self.states[order.order_id] = 'rejected'
                self.ledger.record('order_rejected', order_id=order.order_id, reason=str(error))

    def finalize_pool(self, pool_id):
        pool = self.pools[pool_id]
        commitments = [entry for entry in self.commitments.values() if entry['pool_id'] == pool_id]
        with self.atomic():
            final_price = pool.price
            distribution = pool.finalize(commitments, self.lp_shares[pool_id])
            for commitment, refund in zip(commitments, distribution['seller_refunds']):
                self.ledger.transfer(self.pool_wallet(pool_id), self.wallet(commitment['seller']),
                                     'energy', refund['energy_return'], 'unsold_commitment_refund')
                self.ledger.transfer(commitment['escrow'], self.pool_wallet(pool_id),
                                     'money', refund['money_return'] - refund['fee_return'],
                                     'unexecuted_proceeds_reversal')
            for account, assets in distribution['lp_distribution'].items():
                self.ledger.transfer(self.pool_wallet(pool_id), account, 'energy', assets['energy_mwh'], 'lp_finalization')
                self.ledger.transfer(self.pool_wallet(pool_id), account, 'money', assets['money'], 'lp_finalization')
            self.result.settlement.append({'kind': 'pool', 'pool': pool_id,
                                           'final_price': final_price, **distribution})
            self.ledger.record('pool_closed', pool=pool_id)

    def settle_grid(self):
        for order in self.orders:
            quantity = max(0.0, self.remaining[order.order_id])
            if quantity <= 1e-8:
                continue
            tariff = self.tariffs[order.region][1 if order.side == 'buy' else 0]
            money = tariff * quantity
            source = 'external_grid' if order.side == 'buy' else self.wallet(order.user_id)
            target = self.wallet(order.user_id) if order.side == 'buy' else 'external_grid'
            try:
                with self.ledger.transaction():
                    self.ledger.transfer(source, target, 'energy', quantity, 'grid_fallback')
                    self.ledger.transfer(target, source, 'money', money, 'grid_fallback')
                status = 'settled'
            except ValueError as error:
                status = 'unfunded'
                self.ledger.record('grid_settlement_failed', order_id=order.order_id, reason=str(error))
            self.result.settlement.append({'kind': 'grid', 'order_id': order.order_id,
                'side': order.side, 'energy_mwh': quantity, 'money': money, 'status': status,
                'physical_model': 'external_grid_accounting_only'})

    def finalize(self):
        if self.phase != 'trading':
            raise RuntimeError('Finalization requires the transaction window')
        for pool_id in self.pools:
            self.finalize_pool(pool_id)
        if self.config.settle_with_grid:
            self.settle_grid()
        self.phase = 'closed'
        self.result.diagnostics.update({
            'order_states': self.states, 'routing_records': self.routing_records,
            'matching_timings': self.matching_times,
            'loss_account_mwh': self.ledger.balance('loss_account').energy,
            'grid_backend': type(self.grid).__name__, 'phase': self.phase,
            'auto_funded_simulation_accounts': self.config.auto_fund_accounts,
            'seller_proceeds_policy': 'escrow_until_physical_allocation',
            'rejected_orders': sum(state in {'rejected', 'unmatched'} for state in self.states.values())})
        if self.config.include_ledger:
            self.result.diagnostics['ledger'] = self.ledger.export()
        return self.result

    def run(self):
        self.initialize()
        self.process_orders()
        return self.finalize()
