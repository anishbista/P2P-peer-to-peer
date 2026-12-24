from datetime import date

import pytest

from core.bs_dates import both_dates, calendar, to_bs


def test_known_days():
    assert to_bs(date(2024, 4, 13)) == (2081, 1, 1)
    assert to_bs(date(2026, 12, 23)) == (2083, 9, 8)
    assert both_dates(date(2026, 12, 23)) == "23 Dec 2026 (8 Poush 2083 BS)"
    assert both_dates(date(2026, 12, 23), "ne") == "८ पौष २०८३ (२३ डिसेम्बर २०२६)"


def test_every_year_has_twelve_months_and_a_normal_length():
    for year, months in calendar().days_in_months.items():
        assert len(months) == 12, year
        assert 364 <= sum(months) <= 367, year


@pytest.mark.parametrize("day", [date(2024, 4, 12), date(2100, 1, 1)])
def test_unknown_days_are_not_guessed(day):
    with pytest.raises(ValueError, match="No BS date"):
        to_bs(day)
