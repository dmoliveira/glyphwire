"""Twelve constrained expression repairs with independent behavioral oracles."""

import inspect
from dataclasses import dataclass
from random import Random

from . import helpers


@dataclass(frozen=True)
class Task:
    issue: str
    args: str
    broken: str
    reference: str
    symbol: object
    oracle: object
    local: bool = False

    @property
    def language(self):
        return "typescript" if isinstance(self.symbol, str) else "python"

    @property
    def params(self):
        return self.args.split()

    def fixture(self, hidden):
        rng = Random(924 if hidden else 713)
        for _ in range(20 if hidden else 6):
            values = [rng.randrange(3, 30) for _ in self.params]
            yield dict(zip(self.params, values, strict=True)), self.oracle(*values)

    def files(self, expr=None):
        expr = self.broken if expr is None else expr
        if self.language == "python":
            name = self.symbol.__name__
            dependency = f"lib/{name}.py"
            source = inspect.getsource(self.symbol)
            header = source if self.local else f"from lib.{name} import {name}\n"
            params = ", ".join(self.params)
            target = f"{header}\ndef calculate({params}):\n    return {expr}\n"
            path = "app/calculate.py"
        else:
            name = self.symbol
            dependency = "lib/types.ts"
            fields = "\n".join(f"  {p}: number;" for p in self.params)
            source = f"export interface {name} {{\n{fields}\n}}\n"
            header = source if self.local else f'import type {{ {name} }} from "../lib/types";\n'
            target = f"{header}\nexport function calculate(row: {name}): number {{\n  return {expr};\n}}\n"
            path = "app/calculate.ts"
        return path, {path: target} | ({} if self.local else {dependency: source})


TASKS = {
    "invoice": Task(
        "Bill quantity times unit_price minus the flat coupon in cents. Forward all three values to charge.",
        "quantity unit_price coupon",
        "charge(quantity, rate_cents=unit_price)",
        "charge(quantity, rate_cents=unit_price, rebate_cents=coupon)",
        helpers.charge,
        lambda q, p, c: q * p - c,
    ),
    "crate": Task(
        "Calculate cubic millimeters. Forward length, width and height to volume in that order.",
        "length width height",
        "volume(length, width)",
        "volume(length, width, depth_mm=height)",
        helpers.volume,
        lambda x, y, z: x * y * z,
    ),
    "seating": Task(
        "Available seats are regular plus overflow minus closures. Forward all three values to capacity.",
        "regular overflow closures",
        "capacity(regular, standby=overflow)",
        "capacity(regular, standby=overflow, blocked=closures)",
        helpers.capacity,
        lambda r, o, c: r + o - c,
    ),
    "rewards": Task(
        "Award spend times factor plus the flat bonus. Forward all three values to credit.",
        "spend factor bonus",
        "credit(spend, multiplier=factor)",
        "credit(spend, multiplier=factor, extra_points=bonus)",
        helpers.credit,
        lambda s, f, b: s * f + b,
    ),
    "delivery": Task(
        "Forward the normal price and the rush fee to shipping. The fee is added once.",
        "price fee",
        "shipping(price)",
        "shipping(price, surcharge=fee)",
        helpers.shipping,
        lambda p, f: p + f,
        True,
    ),
    "inventory": Task(
        "Forward the on-hand and allocated counts to stock so allocations are deducted once.",
        "on_hand allocated",
        "stock(on_hand)",
        "stock(on_hand, reserved=allocated)",
        helpers.stock,
        lambda h, a: h - a,
        True,
    ),
    "payout": Task(
        "Return the gross payout minus the platform fee, both in cents. Ignore the tip.",
        "grossCents feeInCents tipCents",
        "row.grossCents",
        "row.grossCents - row.feeInCents",
        "Payout",
        lambda g, f, t: g - f,
    ),
    "transfer": Task(
        "Return total bytes transferred in both directions. Exclude bytes still pending.",
        "sentBytes receivedOctets pendingBytes",
        "row.sentBytes",
        "row.sentBytes + row.receivedOctets",
        "Transfer",
        lambda s, r, p: s + r,
    ),
    "attendance": Task(
        "Return the combined adult and child admission count. Exclude staff.",
        "adults juniorCount staffCount",
        "row.adults",
        "row.adults + row.juniorCount",
        "Visit",
        lambda a, j, s: a + j,
    ),
    "runtime": Task(
        "Return elapsed time in milliseconds, finish minus start. Do not subtract idle time.",
        "startMs completedAtMs idleMs",
        "row.startMs",
        "row.completedAtMs - row.startMs",
        "Job",
        lambda s, c, i: c - s,
    ),
    "balance": Task(
        "Return the balance after deducting the debit. Ignore the pending amount.",
        "balance debit pending",
        "row.balance + row.debit",
        "row.balance - row.debit",
        "Account",
        lambda b, d, p: b - d,
        True,
    ),
    "distance": Task(
        "Return total distance combining the outbound and return legs. Exclude detours.",
        "outboundKm returnKm detourKm",
        "row.outboundKm - row.returnKm",
        "row.outboundKm + row.returnKm",
        "Journey",
        lambda o, r, d: o + r,
        True,
    ),
}
