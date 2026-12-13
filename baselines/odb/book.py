"""Continuous limit-order book with cancellation, amendment, IOC, and FOK."""

from copy import deepcopy
from dataclasses import replace
import heapq
from common.bilateral import execute_pair, feasible_quantity
from common.types import MarketResult


class LimitOrderBook:
    def __init__(self, grid, tariffs):
        self.grid, self.tariffs = grid, tariffs
        self.orders, self.remaining, self.revisions, self.states = {}, {}, {}, {}
        self.heaps = {'buy': [], 'sell': []}
        self.result = MarketResult('ODB')
        self.events = []

    def enqueue(self, order):
        priority = -order.limit_price if order.side == 'buy' else order.limit_price
        heapq.heappush(self.heaps[order.side],
                      (priority, order.arrival, order.order_id, self.revisions[order.order_id]))

    def valid_entry(self, entry):
        _, _, order_id, revision = entry
        return (self.revisions.get(order_id) == revision
                and self.states.get(order_id) in {'open', 'partial'}
                and self.remaining.get(order_id, 0) > 1e-8)

    def cancel(self, order_id, user_id):
        if order_id not in self.orders or self.orders[order_id].user_id != user_id:
            raise ValueError('Cancellation requires the original order owner')
        if self.states[order_id] not in {'open', 'partial'}:
            raise ValueError('Only resting orders can be cancelled')
        self.states[order_id] = 'cancelled'
        self.revisions[order_id] += 1
        self.events.append({'type': 'cancel', 'order_id': order_id,
                            'unfilled_energy': self.remaining[order_id]})

    def amend(self, order_id, user_id, new_remaining, price, arrival):
        if order_id not in self.orders or self.orders[order_id].user_id != user_id:
            raise ValueError('Amendment requires the original order owner')
        if self.states[order_id] not in {'open', 'partial'} or new_remaining <= 0 or price <= 0:
            raise ValueError('Invalid amendment')
        original = self.orders[order_id]
        preserve_priority = price == original.limit_price and new_remaining <= self.remaining[order_id]
        filled = original.energy_mwh - self.remaining[order_id]
        amended = replace(original, energy_mwh=filled + new_remaining, limit_price=price,
                          arrival=original.arrival if preserve_priority else arrival)
        self.orders[order_id] = amended
        self.remaining[order_id] = new_remaining
        self.revisions[order_id] += 1
        self.events.append({'type': 'amend', 'order_id': order_id,
                            'priority_preserved': preserve_priority})
        self.match(amended)
        if self.remaining[order_id] > 1e-8:
            self.enqueue(amended)

    def match(self, incoming):
        opposite = 'sell' if incoming.side == 'buy' else 'buy'
        deferred = []
        while self.heaps[opposite] and self.remaining[incoming.order_id] > 1e-8:
            entry = heapq.heappop(self.heaps[opposite])
            if not self.valid_entry(entry):
                continue
            maker = self.orders[entry[2]]
            buyer, seller = (incoming, maker) if incoming.side == 'buy' else (maker, incoming)
            if buyer.limit_price < seller.limit_price:
                deferred.append(entry)
                break
            maximum = min(self.remaining[buyer.order_id], self.remaining[seller.order_id])
            quantity = feasible_quantity(buyer, seller, maximum, self.grid, self.remaining)
            if quantity <= 1e-8:
                deferred.append(entry)
                continue
            quote = self.grid.quote(seller.node, buyer.node, quantity)
            seller_price = maker.limit_price
            buyer_price = seller_price * quote.injected_mwh / quantity
            executed = execute_pair(buyer, seller, quantity, buyer_price, seller_price,
                                    self.grid, self.remaining, self.tariffs, self.result)
            if not executed:
                deferred.append(entry)
                continue
            for order in (buyer, seller):
                self.states[order.order_id] = 'filled' if self.remaining[order.order_id] < 1e-8 else 'partial'
            self.events.append({'type': 'fill', 'maker': maker.order_id,
                                'taker': incoming.order_id, 'delivered_mwh': quantity,
                                'resting_price': seller_price})
            if self.remaining[maker.order_id] > 1e-8:
                deferred.append(entry)
        for entry in deferred:
            heapq.heappush(self.heaps[opposite], entry)

    def submit(self, order, time_in_force='GTC'):
        if order.order_id in self.orders or time_in_force not in {'GTC', 'IOC', 'FOK'}:
            raise ValueError('Duplicate order or unsupported time-in-force')
        snapshot = deepcopy({key: value for key, value in self.__dict__.items() if key != 'grid'})
        grid_state = deepcopy(self.grid.__dict__)
        self.orders[order.order_id] = order
        self.remaining[order.order_id] = order.energy_mwh
        self.revisions[order.order_id] = 0
        self.states[order.order_id] = 'open'
        self.events.append({'type': 'submit', 'order_id': order.order_id, 'time_in_force': time_in_force})
        self.match(order)
        if time_in_force == 'FOK' and self.remaining[order.order_id] > 1e-8:
            grid = self.grid
            self.__dict__.clear()
            self.__dict__.update(snapshot)
            self.grid = grid
            self.grid.__dict__.clear()
            self.grid.__dict__.update(grid_state)
            self.orders[order.order_id] = order
            self.remaining[order.order_id] = order.energy_mwh
            self.states[order.order_id] = 'cancelled_fok'
            self.revisions[order.order_id] = 0
            self.events.append({'type': 'cancel_fok', 'order_id': order.order_id})
        elif self.remaining[order.order_id] > 1e-8:
            if time_in_force == 'IOC':
                self.states[order.order_id] = 'cancelled_ioc'
                self.events.append({'type': 'cancel_ioc', 'order_id': order.order_id})
            else:
                self.enqueue(order)

    def finish(self):
        self.result.diagnostics = {'allocation': 'continuous_price_time_priority',
            'events': self.events, 'order_states': self.states, 'remaining': self.remaining,
            'supported_time_in_force': ['GTC', 'IOC', 'FOK'],
            'price_rule': 'resting_price_with_buyer_loss_compensation',
            'portfolio_scheduling': 'separate_unit_commitment_interface'}
        return self.result
