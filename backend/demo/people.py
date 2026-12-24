"""Who the demo people are: 19 with a story, and a crowd that comes out the same every time.

Everything here is invented. Surnames are always "Demo", so nobody is mistaken for a real person
and a name says nothing about caste or origin.
"""

import json
import random
from dataclasses import dataclass
from datetime import date
from functools import cache

from django.conf import settings

from core.clock import add_months
from core.models import Role
from integrations.outside.mocks import invent_id_number, invent_world

SEED_FILE = settings.BASE_DIR.parent / "seed" / "demo_people.json"
CROWD_SEED = 2083
CROWD_BORROWERS = 200
CROWD_LENDERS = 100
# Our own invented range: 97900 and five more digits. Nothing is ever sent to it.
PHONE_PREFIX = "+97797900"
# The register has another name for Kiran, so the ID check stops him.
OTHER_REGISTERED_NAMES = {"DEMO-B05": "Karan Demo"}

FIRST_NAMES = [
    "Aarav",
    "Abina",
    "Ajay",
    "Alina",
    "Amrita",
    "Anil",
    "Anju",
    "Arjun",
    "Asha",
    "Ashok",
    "Bandana",
    "Bibek",
    "Bimala",
    "Bina",
    "Bishal",
    "Chandra",
    "Deepa",
    "Dinesh",
    "Durga",
    "Ganesh",
    "Ishwor",
    "Janak",
    "Jyoti",
    "Kabita",
    "Kamala",
    "Kishor",
    "Kopila",
    "Krishna",
    "Lalita",
    "Madan",
    "Manisha",
    "Manoj",
    "Meena",
    "Milan",
    "Mohan",
    "Muna",
    "Naresh",
    "Niraj",
    "Nisha",
    "Prabin",
    "Prem",
    "Puja",
    "Rabin",
    "Radha",
    "Rajan",
    "Rita",
    "Roshan",
    "Sabina",
    "Sagar",
    "Samjhana",
    "Sanjay",
    "Santosh",
    "Saraswati",
    "Shanti",
    "Sunil",
    "Sunita",
    "Suman",
    "Tara",
    "Uma",
    "Yogesh",
]
PLACES = [
    ("koshi", "Morang", "Biratnagar"),
    ("madhesh", "Dhanusha", "Janakpur"),
    ("bagmati", "Kathmandu", "Kathmandu"),
    ("gandaki", "Kaski", "Pokhara"),
    ("lumbini", "Rupandehi", "Butwal"),
    ("karnali", "Surkhet", "Birendranagar"),
    ("sudurpashchim", "Kailali", "Dhangadhi"),
]


@dataclass(frozen=True)
class DemoPerson:
    code: str
    first_name: str
    phone: str
    role: Role
    age: int
    gender: str
    place: tuple[str, str, str]
    source: str  # of income: salary or business
    nid_number: str
    world: dict

    @property
    def full_name(self) -> str:
        return f"{self.first_name} Demo"

    @property
    def registered_name(self) -> str:
        return OTHER_REGISTERED_NAMES.get(self.code, self.full_name)

    @property
    def passes_id_check(self) -> bool:
        return self.registered_name == self.full_name

    def born(self, today: date) -> date:
        """A birthday half a year ago, so the age stays right while the demo clock moves a bit."""
        return add_months(today, -12 * self.age - 6)


def _person(rng, *, code, name, phone, role, world, age=None, source=None) -> DemoPerson:
    # Always draw everything, so one person's details never shift those of the next.
    drawn_age, gender = rng.randint(21, 60), rng.choice(["male", "female", "other"])
    place, drawn_source = rng.choice(PLACES), rng.choice(["salary", "salary", "business"])
    return DemoPerson(
        code=code,
        first_name=name,
        phone=f"{PHONE_PREFIX}{phone:05d}",
        role=role,
        age=age or drawn_age,
        gender=gender,
        place=place,
        source=source or drawn_source,
        nid_number=invent_id_number(rng),
        world=world,
    )


def _with_story(rng) -> list[DemoPerson]:
    seed = json.loads(SEED_FILE.read_text())
    people = []
    for number, row in enumerate(seed["borrowers"], start=1):
        people.append(
            _person(
                rng,
                code=row["id"],
                name=row["name"].removesuffix(" Demo"),
                phone=100 + number,
                role=Role.BORROWER,
                age=row["user"]["age_years"],
                source=row["user"]["account_type"].lower(),
                world={key: row[key] for key in ("bureau", "income", "bank", "device")},
            )
        )
    for number, row in enumerate(seed["lenders"], start=1):
        world = invent_world(rng)
        world["bank"] |= {
            "balance": row["mock_bank_balance"],
            "name_match_pct": row["name_match_pct"],
        }
        world["device"] = {"other_accounts": row["other_accounts_on_phone"]}
        people.append(
            _person(
                rng,
                code=row["id"],
                name=row["name"].removesuffix(" Demo"),
                phone=200 + number,
                role=Role.LENDER,
                world=world,
            )
        )
    return people


def _crowd(rng) -> list[DemoPerson]:
    people = []
    for letter, role, count, first_phone in [
        ("B", Role.BORROWER, CROWD_BORROWERS, 1000),
        ("L", Role.LENDER, CROWD_LENDERS, 2000),
    ]:
        for number in range(1, count + 1):
            world = invent_world(rng)
            if role == Role.LENDER:
                world["bank"]["balance"] = rng.randrange(5, 101) * 10_000
            people.append(
                _person(
                    rng,
                    code=f"CROWD-{letter}{number:03d}",
                    name=rng.choice(FIRST_NAMES),
                    phone=first_phone + number,
                    role=role,
                    world=world,
                )
            )
    return people


def seed_row(code: str) -> dict:
    """What the seed file says about one person with a story."""
    seed = json.loads(SEED_FILE.read_text())
    return next(row for row in [*seed["borrowers"], *seed["lenders"]] if row["id"] == code)


@cache
def demo_people() -> list[DemoPerson]:
    return [*_with_story(random.Random(CROWD_SEED)), *_crowd(random.Random(CROWD_SEED + 1))]
