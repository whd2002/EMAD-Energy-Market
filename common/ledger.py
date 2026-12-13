"""Double-entry energy/money transfers and append-only audit records."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json
import math


@dataclass
class Balance:
    energy: float = 0.0
    money: float = 0.0


class Ledger:
    def __init__(self, tolerance=1e-8):
        self.accounts = {}
        self.events = []
        self.tolerance = tolerance
        self.initial_totals = Balance()

    def open(self, account, energy=0.0, money=0.0):
        if account in self.accounts:
            raise ValueError(f'Duplicate account: {account}')
        if any(not math.isfinite(value) or value < 0 for value in (energy, money)):
            raise ValueError('Opening balances must be finite and nonnegative')
        self.accounts[account] = Balance(float(energy), float(money))
        self.initial_totals.energy += energy
        self.initial_totals.money += money
        self.record('account_opened', account=account, energy=energy, money=money)

    def balance(self, account):
        if account not in self.accounts:
            raise KeyError(f'Unknown account: {account}')
        return self.accounts[account]

    def transfer(self, source, target, asset, amount, reference=''):
        if asset not in {'energy', 'money'}:
            raise ValueError('Asset must be energy or money')
        if not math.isfinite(amount) or amount < -self.tolerance:
            raise ValueError('Transfer amount must be finite and nonnegative')
        amount = max(0.0, float(amount))
        sender, recipient = self.balance(source), self.balance(target)
        if getattr(sender, asset) + self.tolerance < amount:
            raise ValueError(f'Insufficient {asset} in {source}')
        if source == target or amount == 0:
            return
        setattr(sender, asset, getattr(sender, asset) - amount)
        setattr(recipient, asset, getattr(recipient, asset) + amount)
        self.record('transfer', source=source, target=target, asset=asset,
                    amount=amount, reference=reference)

    def record(self, event_type, **payload):
        previous = self.events[-1]['digest'] if self.events else '0' * 64
        event = {'sequence': len(self.events), 'type': event_type,
                 'previous_digest': previous, 'payload': payload}
        encoded = json.dumps(event, sort_keys=True, allow_nan=False).encode()
        event['digest'] = hashlib.sha256(encoded).hexdigest()
        self.events.append(event)

    @contextmanager
    def transaction(self):
        accounts, events = deepcopy(self.accounts), len(self.events)
        initial_totals = deepcopy(self.initial_totals)
        try:
            yield self
        except Exception:
            self.accounts = accounts
            self.initial_totals = initial_totals
            del self.events[events:]
            raise

    def export(self):
        energy = sum(balance.energy for balance in self.accounts.values())
        money = sum(balance.money for balance in self.accounts.values())
        return {'accounts': {name: asdict(balance) for name, balance in self.accounts.items()},
                'events': deepcopy(self.events),
                'conservation_residual': {'energy': energy - self.initial_totals.energy,
                                          'money': money - self.initial_totals.money},
                'journal_kind': 'simulation_hash_chain_not_a_blockchain'}
