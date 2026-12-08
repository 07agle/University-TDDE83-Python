"""Tester för kalenderlogik."""

from datetime import datetime

import pytest

from event_calendar import Calendar
from models import Event, TimeSlot
from storage import DictStorage, ListStorage


def make_slot(start_hour: int, end_hour: int) -> TimeSlot:
    """Skapar ett tidsfönster i hela timmar den 15 mars 2024.

    Args:
        start_hour: Timmen då tidsfönstret börjar
        end_hour: Timmen då tidsfönstret slutar

    Returns:
        Tidsfönstret från start_hour:00 till end_hour:00
    """
    return TimeSlot(
        datetime(2024, 3, 15, start_hour, 0), datetime(2024, 3, 15, end_hour, 0)
    )


@pytest.fixture(params=[ListStorage, DictStorage])
def calendar(request: pytest.FixtureRequest) -> Calendar:
    """Skapar en tom kalender med den lagring som pytest valt.

    Args:
        request: Pytests fixturförfrågan med den valda lagringsklassen.

    Returns:
        En ny kalender med en ny instans av den valda lagringen.
    """
    return Calendar(request.param())


def test_add_and_get_event(calendar: Calendar) -> None:
    """Test: Lägg till två händelser och hämta var och en via sitt id."""
    event = Event("evt1", "Test", make_slot(10, 11))
    lunch = Event("evt2", "Lunch", make_slot(12, 13))

    calendar.add_event(event)
    calendar.add_event(lunch)
    retrieved = calendar.get_event("evt1")

    assert retrieved is not None
    assert retrieved.title == "Test"
    assert calendar.get_event("evt2") == lunch


def test_cancel_event(calendar: Calendar) -> None:
    """cancel_event() returnerar True för en händelse som finns,
    och händelsen är därefter markerad som avbokad när ni hämtar den igen ur kalendern."""
    event = Event("evt1", "Test", make_slot(10, 11))
    calendar.add_event(event)
    assert calendar.cancel_event(event.event_id) == True
    assert calendar.get_event(event.event_id).cancelled == True


def test_find_conflicts(calendar: Calendar) -> None:
    """find_conflicts() hittar alla par i konflikt, inga andra,
    inget par två gånger och inget par där en händelse är avbokad.
    Välj händelserna själva, så att minst två olika konfliktpar finns samtidigt,
    och skriv i testets docstring vilket fel i koden varje del av testet skulle fånga."""
    event = Event("evt1", "Test", make_slot(10, 11))
    lunch = Event("evt2", "Lunch", make_slot(12, 13))
    meeting = Event("evt3", "Meeting", make_slot(12, 14))
    lecture = Event("evt4", "Meeting", make_slot(12, 14), cancelled=True)
    event2 = Event("evt5", "Meeting", make_slot(1, 3))
    event3 = Event("evt6", "Meeting", make_slot(2, 3))
    calendar.add_event(event)
    calendar.add_event(lunch)
    calendar.add_event(meeting)
    calendar.add_event(lecture)
    calendar.add_event(event2)
    calendar.add_event(event3)

    assert calendar.find_conflicts() == [("evt2", "evt3"), ("evt5", "evt6")]


def test_add_event_duplicate_id(calendar: Calendar) -> None:
    """add_event() kastar ert valda undantag när en händelse med samma event_id redan finns i kalendern,
    och get_event() ger därefter fortfarande den händelse som lades till först.
    Använd pytest.raises, som test_timeslot_invalid_times i test_models.py."""
    event = Event("evt1", "Test", make_slot(10, 11))
    event2 = Event("evt1", "Meeting", make_slot(1, 3))
    calendar.add_event(event)
    with pytest.raises(ValueError):
        calendar.add_event(event2)
    assert calendar.get_event("evt1").title == "Test"


def test_has_conflicts(calendar: Calendar) -> None:
    """has_conflicts() ger True för en händelse i kalendern som överlappar en annan.
    Den ger False för en händelse i kalendern som inte överlappar någon annan -
    händelsen själv räknas inte - och False för den första händelsen igen när den andra har avbokats med cancel_event(),
    och för den avbokade händelsen själv."""
    event = Event("evt1", "Test", make_slot(10, 11))
    event2 = Event("evt2", "Meeting", make_slot(9, 11))
    event3 = Event("evt3", "Meeting", make_slot(15, 17))
    calendar.add_event(event)
    calendar.add_event(event2)
    calendar.add_event(event3)

    assert calendar.has_conflicts(event2) == True
    assert calendar.has_conflicts(event3) == False

    calendar.cancel_event(event2.event_id)
    assert calendar.has_conflicts(event2) == False
