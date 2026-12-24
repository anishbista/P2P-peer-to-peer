import random
from decimal import Decimal

import pytest

from money.split import Holding, Part, split

D = Decimal


def pay(holdings, principal, interest):
    """The parts, and what everyone has afterwards."""
    parts = split(principal, interest, holdings)
    assert sum(part.principal for part in parts) == principal
    assert sum(part.interest for part in parts) == interest
    after = [
        Holding(had.share, had.principal + part.principal, had.interest + part.interest)
        for had, part in zip(holdings, parts, strict=True)
    ]
    return parts, after


def test_eight_equal_lenders_get_the_same_to_the_paisa():
    """docs/ARCHITECTURE.md, "Splitting to the paisa"."""
    parts, _ = pay([Holding(D(25000))] * 8, D("15916.51"), D("1666.67"))
    amounts = sorted(part.amount for part in parts)
    assert amounts == [D("2197.89")] * 2 + [D("2197.90")] * 6
    assert sum(amounts) == D("17583.18")


def test_shares_of_different_sizes():
    parts, _ = pay([Holding(D(10000)), Holding(D(20000)), Holding(D(70000))], D("0.10"), D("0.05"))
    assert [part.principal for part in parts] == [D("0.01"), D("0.02"), D("0.07")]
    # 0.5, 1 and 3.5 paisa: the one left over goes to one of the two halves, never to the second.
    assert parts[1].interest == D("0.01")
    assert sum(part.interest for part in parts) == D("0.05")


@pytest.mark.parametrize("seed", range(25))
def test_a_whole_loan_gives_everyone_exactly_their_share(seed):
    rng = random.Random(seed)
    equal = seed % 2
    count = rng.randint(1, 20)
    shares = [D(25000)] * count if equal else [D(rng.randint(1000, 25000)) for _ in range(count)]
    holdings, left = [Holding(share) for share in shares], sum(shares)
    months = rng.randint(3, 36)
    for month in range(1, months + 1):
        usual = (sum(shares) / months).quantize(D("0.01")) + D(rng.randint(-99, 99)) / 100
        principal = left if month == months else usual
        parts, holdings = pay(holdings, principal, D(rng.randint(0, 300000)) / 100)
        left -= principal
        if equal:
            amounts = [part.amount for part in parts]
            assert max(amounts) - min(amounts) <= D("0.01")
            # Nor does the same lender miss the paisa every month.
            totals = [holding.principal + holding.interest for holding in holdings]
            assert max(totals) - min(totals) <= D("0.02")
    assert [holding.principal for holding in holdings] == shares


def test_paying_off_early_ends_with_exactly_the_share():
    holdings = [Holding(D(25000))] * 3 + [Holding(D("12345.67"))]
    _, holdings = pay(holdings, D("7001.01"), D("727.88"))
    _, holdings = pay(holdings, sum(h.share for h in holdings) - D("7001.01"), D("13.37"))
    assert [h.principal for h in holdings] == [h.share for h in holdings]


@pytest.mark.parametrize(
    ("principal", "interest"), [("100.01", "0"), ("-1", "0"), ("1", "-1"), ("0.001", "0")]
)
def test_what_does_not_fit_is_refused(principal, interest):
    with pytest.raises(ValueError, match="paisa|does not fit"):
        split(D(principal), D(interest), [Holding(D(60)), Holding(D(40))])


def test_part_adds_up():
    assert Part(D("1.10"), D("0.05")).amount == D("1.15")
