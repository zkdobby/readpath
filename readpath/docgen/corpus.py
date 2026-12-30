"""Procedural text for public documents: budgets, minutes, notices, course guides and service changes.

Every sentence is assembled from a seeded random stream, so no two tasks share their text and a miner cannot
look an answer up. The vocabulary is plain ASCII so every glyph is in WinAnsi.
"""

from __future__ import annotations

import random

PLACES = ["Riverside", "Maple Grove", "Cedar Falls", "Harbor Point", "Lakeview", "Pine Ridge", "Fairmont",
          "Oak Hollow", "Brookfield", "Silver Lake", "Westbury", "Granite Bay", "Elm Creek", "Summit Valley",
          "North Haven", "Stone Bridge", "Willow Bend", "Clearwater", "Ashford", "Red Mesa"]
BODIES = ["County", "City", "Township", "School District", "Transit Authority", "Water District", "Library Board",
          "Health Department", "Parks Department", "Housing Authority"]
FIRST = ["Maria", "James", "Aisha", "Daniel", "Priya", "Robert", "Lena", "Omar", "Grace", "Victor", "Mei",
         "Samuel", "Nora", "Elijah", "Fatima", "Lucas", "Hannah", "Tomas", "Ruth", "Kenji"]
LAST = ["Alvarez", "Brooks", "Chen", "Dube", "Evans", "Fischer", "Gupta", "Hughes", "Ito", "Jensen", "Kowalski",
        "Lopez", "Mensah", "Novak", "Okafor", "Patel", "Quinn", "Rossi", "Silva", "Turner"]
FUNDS = ["Roads", "Parks", "Libraries", "Public Safety", "Water", "Housing", "Transit", "Health", "Schools",
         "Sanitation", "Emergency Services", "Senior Services", "Broadband", "Stormwater"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ROUTES = ["Route 4", "Route 7", "Route 12", "Route 15", "Route 21", "Route 30", "Blue Line", "Green Line",
          "Harbor Shuttle", "Night Owl 9"]
COURSES = ["Biology", "Algebra II", "World History", "Chemistry", "English Composition", "Statistics",
           "Civics", "Physics", "Spanish I", "Computer Science"]
VERBS_UP = ["rose", "grew", "increased", "climbed"]
VERBS_DOWN = ["fell", "dropped", "declined", "decreased"]


class Text:
    def __init__(self, rng: random.Random):
        self.r = rng

    def pick(self, seq):
        return self.r.choice(seq)

    def person(self) -> str:
        return f"{self.pick(FIRST)} {self.pick(LAST)}"

    def date(self, year: int) -> str:
        return f"{self.pick(MONTHS)} {self.r.randint(1, 28)}, {year}"

    def money(self, lo: float = 0.4, hi: float = 48.0) -> str:
        return f"{self.r.uniform(lo, hi):.1f}"

    def pct(self, lo: int = 1, hi: int = 18) -> int:
        return self.r.randint(lo, hi)

    def sentence(self, topic: str, year: int) -> str:
        r = self.r
        fund = topic or self.pick(FUNDS)
        templates = [
            lambda: f"{fund} spending {self.pick(VERBS_UP)} by {self.pct()} percent compared with {year - 1}.",
            lambda: f"{fund} costs {self.pick(VERBS_DOWN)} by {self.pct()} percent after the {self.pick(MONTHS)} review.",
            lambda: f"The {fund.lower()} program served {r.randint(120, 9800):,} residents in {year - 1}.",
            lambda: f"Staff expect {r.randint(2, 40)} new projects to open before {self.pick(MONTHS)}.",
            lambda: f"A public hearing on {fund.lower()} is set for {self.pick(WEEKDAYS)}, {self.date(year)}.",
            lambda: f"{self.person()} presented the {fund.lower()} report and answered {r.randint(3, 19)} questions.",
            lambda: f"Grant funds of {self.money()} million cover part of the {fund.lower()} plan.",
            lambda: f"Residents may comment online until {self.date(year)} or by calling the clerk.",
            lambda: f"The board approved {r.randint(2, 9)} contracts worth {self.money()} million in total.",
            lambda: f"Waiting times for {fund.lower()} requests fell from {r.randint(20, 60)} to {r.randint(4, 19)} days.",
            lambda: f"The {fund.lower()} reserve now holds {self.money(1, 12)} million, or {r.randint(30, 120)} days of costs.",
            lambda: f"Maintenance backlogs remain on {r.randint(3, 60)} sites across {self.pick(PLACES)}.",
            lambda: f"Members asked staff to report back on {fund.lower()} outcomes by {self.pick(MONTHS)}.",
            lambda: (f"Federal rules require the {fund.lower()} office to publish a plan every "
                     f"{r.choice(['year', 'two years', 'quarter'])}."),
        ]
        return r.choice(templates)()

    def paragraph(self, topic: str, year: int, n: int | None = None) -> str:
        n = n or self.r.randint(2, 5)
        return " ".join(self.sentence(topic, year) for _ in range(n))

    def item(self, topic: str, year: int) -> str:
        r = self.r
        templates = [
            lambda: f"Approve the {topic.lower()} contract with {self.pick(LAST)} Services",
            lambda: f"Review {r.randint(2, 12)} applications for the {topic.lower()} grant",
            lambda: f"Hear the {self.pick(MONTHS)} report from {self.person()}",
            lambda: f"Set the {topic.lower()} fee at {r.randint(5, 95)} dollars a month",
            lambda: f"Schedule a site visit to {self.pick(PLACES)} on {self.pick(WEEKDAYS)}",
            lambda: f"Publish the {topic.lower()} survey results by {self.date(year)}",
            lambda: f"Bring {r.randint(2, 30)} vehicles into service before winter",
            lambda: f"Extend evening hours at {r.randint(2, 9)} branch offices",
        ]
        return r.choice(templates)()


def doc_title(t: Text, kind: str, place: str, body: str, year: int) -> str:
    return {
        "budget": f"{place} {body} budget summary {year}",
        "minutes": f"{place} {body} meeting minutes, {t.pick(MONTHS)} {year}",
        "notice": f"Public notice: {t.pick(FUNDS).lower()} changes in {place}",
        "course": f"{place} {t.pick(COURSES)} course guide {year}",
        "transit": f"{place} service changes for {t.pick(ROUTES)}, {year}",
    }[kind]
