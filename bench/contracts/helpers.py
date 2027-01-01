"""Trusted functions used by the Python fixtures."""


def charge(units: int, *, rate_cents: int, rebate_cents: int = 0) -> int:
    return units * rate_cents - rebate_cents


def volume(width: int, height: int, *, depth_mm: int = 1) -> int:
    return width * height * depth_mm


def capacity(seats: int, *, standby: int = 0, blocked: int = 0) -> int:
    return seats + standby - blocked


def credit(amount: int, *, multiplier: int = 1, extra_points: int = 0) -> int:
    return amount * multiplier + extra_points


def shipping(base: int, *, surcharge: int = 0) -> int:
    return base + surcharge


def stock(total: int, *, reserved: int = 0) -> int:
    return total - reserved
