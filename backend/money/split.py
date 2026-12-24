"""Shares one payment of a borrower out among the lenders, to the paisa. No database here."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Holding:
    """What one lender owns of the loan, and what they got of it before this payment."""

    share: Decimal
    principal: Decimal = Decimal(0)
    interest: Decimal = Decimal(0)


@dataclass(frozen=True)
class Part:
    principal: Decimal
    interest: Decimal

    @property
    def amount(self) -> Decimal:
        return self.principal + self.interest


def _paisa(value: Decimal) -> int:
    paisa = value * 100
    if paisa != int(paisa):
        raise ValueError(f"{value} is not a whole number of paisa.")
    return int(paisa)


def _give(amount: int, shares: list[int], order) -> list[int]:
    """Everyone gets their part rounded down. The paisa left over go one by one to the first in
    line: `order(index, what they have so far)`, the smallest first."""
    whole = sum(shares)
    parts = [amount * share // whole for share in shares]
    line = sorted(range(len(shares)), key=lambda index: (*order(index, parts[index]), index))
    for index in line[: amount - sum(parts)]:
        parts[index] += 1
    return parts


def split(principal: Decimal, interest: Decimal, holdings: list[Holding]) -> list[Part]:
    """Principal and interest are split separately, and each adds up exactly.

    The paisa left over go to the largest remainders, counted from the first payment on, and then
    to whoever got the least so far. So over the whole loan nobody is favoured, and the last
    payment brings everyone to exactly their share.
    """
    shares = [_paisa(holding.share) for holding in holdings]
    had = [_paisa(holding.principal) for holding in holdings]
    had_interest = [_paisa(holding.interest) for holding in holdings]
    now, now_interest, whole = _paisa(principal), _paisa(interest), sum(shares)
    if min(now, now_interest) < 0 or sum(had) + now > whole:
        raise ValueError("The payment does not fit the loan.")

    def owed(amount: int, index: int) -> Fraction:
        return Fraction(amount * shares[index], whole)

    before = sum(had) + sum(had_interest)

    def ahead(index: int) -> Fraction:
        """How much more than their part they got so far, loan and interest together."""
        return had[index] + had_interest[index] - owed(before, index)

    if sum(had) + now == whole:
        parts = [share - got for share, got in zip(shares, had, strict=True)]
    else:
        so_far = sum(had) + now
        parts = _give(now, shares, lambda i, part: (had[i] + part - owed(so_far, i), ahead(i)))

    # First to those who got less than their part of this payment as a whole. Without this, equal
    # lenders could be 2 paisa apart: one for the principal and one for the interest.
    interests = _give(
        now_interest,
        shares,
        lambda i, part: (parts[i] + part - owed(now + now_interest, i), ahead(i)),
    )
    if min(parts) < 0:
        raise ValueError("A lender would get less than nothing.")
    return [
        Part(Decimal(one) / 100, Decimal(two) / 100)
        for one, two in zip(parts, interests, strict=True)
    ]
