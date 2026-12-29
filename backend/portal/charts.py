"""The charts of the dashboard: what was chosen, and where each mark goes. The template draws them.

`reports.figures` and `los.services` count. Sizes are percentages, so a chart fits every screen.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, Decimal
from urllib.parse import urlencode

from los import services as los
from reports import figures
from reports.models import share_of

PERIODS = {"3": "3 months", "6": "6 months", "12": "12 months", "all": "All"}
FIRST_PERIOD = "12"
STAGES = {
    "IN_REVIEW": "Waiting for staff",
    "NEEDS_INFO": "Waiting for the user",
    "LISTED": "Looking for lenders",
    "SIGNING": "Waiting for signatures",
    "FUNDING": "Collecting the money",
}
MOST_ROWS = 20
MOST_NAMES = 12  # of months below a chart


def _pct(part, whole) -> str:
    """As CSS wants it."""
    return f"{Decimal(part) * 100 / whole:.2f}" if whole else "0"


# --- What was chosen ---


@dataclass(frozen=True)
class Choice:
    """The address of the page holds it, so a link or "Back" shows the same page again."""

    period: str
    month: date | None
    stage: str

    def link(self, **changes) -> str:
        chosen = {
            "months": self.period if self.period != FIRST_PERIOD else "",
            "month": f"{self.month:%Y-%m}" if self.month else "",
            "stage": self.stage,
        } | changes
        return "?" + urlencode({key: value for key, value in chosen.items() if value})


def _month(text: str) -> date | None:
    try:
        return date.fromisoformat(f"{text}-01")
    except ValueError:
        return None


def _choice(asked, may_see_requests: bool) -> Choice:
    """Whatever is unknown, or not for this person, counts as not chosen."""
    period, stage = asked.get("months"), asked.get("stage")
    return Choice(
        period=period if period in PERIODS else FIRST_PERIOD,
        month=_month(asked.get("month", "")),
        stage=stage if may_see_requests and stage in STAGES else "",
    )


# --- The scale on the left ---


@dataclass(frozen=True)
class Axis:
    top: Decimal
    ticks: list[tuple[str, str]]  # (how high, what it says)


def _short(value: Decimal, top: Decimal) -> str:
    for size, letter in ((1_000_000, "M"), (1_000, "K")):
        if top >= size * 10 or (letter == "M" and top >= size):
            return f"{(value / size).normalize():f}{letter}" if value else "0"
    return f"{value.normalize():,f}" if value else "0"


def axis(most: Decimal, unit: str = "") -> Axis:
    """At most five round steps that reach `most`, which is above zero."""
    rough = most / 5
    size = Decimal(10) ** rough.adjusted()
    step = next(size * n for n in (1, 2, 5, 10) if size * n >= rough)
    steps = int((most / step).to_integral_value(ROUND_CEILING))
    top = step * steps
    return Axis(top, [(_pct(n, steps), _short(step * n, top) + unit) for n in range(steps + 1)])


# --- The charts ---


def _month_columns(months, choice: Choice, money: Axis, late: Axis) -> list[dict]:
    every = -(-len(months) // MOST_NAMES)
    columns = []
    for place, month in enumerate(months):
        is_chosen = month.first == choice.month
        columns.append(
            {
                "month": month,
                "is_chosen": is_chosen,
                # A second click closes the list again.
                "link": choice.link(month="" if is_chosen else f"{month.first:%Y-%m}"),
                # Counted from the newest, so this month always has its name.
                "is_named": (len(months) - 1 - place) % every == 0,
                "tip_left": place * 2 >= len(months),
                "lent": _pct(month.lent, money.top),
                "repaid": _pct(month.repaid, money.top),
                "late": None if month.late_pct is None else _pct(month.late_pct, late.top),
            }
        )
    return columns


def _line(columns) -> str:
    """An SVG path in a box of 100 by 100. It stops where a month has no number."""
    path, draws = [], False
    for place, column in enumerate(columns):
        if column["late"] is None:
            draws = False
            continue
        x, y = _pct(2 * place + 1, 2 * len(columns)), 100 - Decimal(column["late"])
        path.append(f"{'L' if draws else 'M'}{x} {y}")
        draws = True
    return " ".join(path)


def _running(shown) -> list[dict]:
    """The money still out: on time, then the late groups."""
    now = shown.figures
    parts = [("on-time", "", "On time", shown.on_time, now.still_out - now.late_out)]
    parts += [(f"late-{g.key}", g.key, g.label, g.loans, g.left) for g in shown.late]
    return [
        {
            "css": css,
            "group": group,
            "label": label,
            "loans": loans,
            "left": left,
            "share": share_of(left, now.still_out),
            "width": _pct(left, now.still_out),
            "has_room": left * 10 >= now.still_out,
        }
        for css, group, label, loans, left in parts
    ]


def _stages(choice: Choice) -> list[dict]:
    counts = los.under_way()
    most = max(counts.values())
    return [
        {
            "label": label,
            "count": counts[status],
            "width": _pct(counts[status], most),
            "is_chosen": status == choice.stage,
            "link": choice.link(stage="" if status == choice.stage else status),
        }
        for status, label in STAGES.items()
    ]


def dashboard(asked, *, may_see_requests: bool) -> dict:
    """Everything the page shows. `asked`: the part of the address after the "?"."""
    choice = _choice(asked, may_see_requests)
    shown = figures.dashboard()
    count = None if choice.period == "all" else int(choice.period)
    months = figures.by_month(count, shown.figures)
    money = axis(max([Decimal(1), *(max(m.lent, m.repaid) for m in months)]))
    # Never less than 10%, or a small share would look like a mountain.
    late = axis(max([Decimal(10), *(m.late_pct for m in months if m.late_pct is not None)]), "%")
    columns = _month_columns(months, choice, money, late)
    context = {
        "shown": shown,
        "periods": [
            {"label": label, "is_chosen": key == choice.period, "link": choice.link(months=key)}
            for key, label in PERIODS.items()
        ],
        "columns": columns,
        "money_axis": money,
        "late_axis": late,
        "late_line": _line(columns),
        "running": _running(shown),
        "stages": _stages(choice),
        "may_see_requests": may_see_requests,
        "most_rows": MOST_ROWS,
    }
    if choice.month:
        loans = figures.paid_out_in(choice.month)
        context["chosen_month"] = {
            "first": choice.month,
            "loans": loans[:MOST_ROWS],
            "count": loans.count(),
            "close": choice.link(month=""),
        }
    if choice.stage:
        rows = los.waiting(choice.stage)
        context["chosen_stage"] = {
            "label": STAGES[choice.stage],
            "rows": rows[:MOST_ROWS],
            "count": len(rows),
            "close": choice.link(stage=""),
        }
    return context
